#!/usr/bin/env python3
"""コンポーネント間の非同期呼び出しとストリームの 1 回あたりの時間を、Wasmtime と同じコンポーネントで比べる。

wasm_async.py [--runs N]

blood、clang、wasm-tools、wasmtime を PATH に入れておく。n 回の実行時間から 1 回だけの実行時間を引き、n で割る。
"""
import argparse, os, pathlib, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = {
    "eager": (10_000_000, "async 関数の呼び出し。相手はその場で task.return する"),
    "yield": (3_000_000, "相手が一度譲ってから返す。呼び出し側は waitable-set で待つ"),
    "stream": (65_535, "stream<u8> で 64 KiB を渡す"),
}
FLAGS = ["-W", "component-model-async,component-model-async-stackful"]

# 呼ばれる側。
CALLEE = '''
  (component $D
    (core module $Memory (memory (export "mem") 16))
    (core instance $memory (instantiate $Memory))
    (core module $DM
      (import "" "mem" (memory 16))
      (import "" "task.return" (func $ret (param i32)))
      (import "" "stream.read" (func $read (param i32 i32 i32) (result i32)))
      (import "" "stream.drop" (func $drop (param i32)))
      (import "" "waitable.join" (func $join (param i32 i32)))
      (import "" "set.new" (func $set (result i32)))
      (global $sum (mut i32) (i32.const 0)) (global $s (mut i32) (i32.const 0)) (global $ws (mut i32) (i32.const 0))
      (func (export "eager") (param i32) (result i32) (call $ret (i32.add (local.get 0) (i32.const 1))) (i32.const 0))
      (func (export "yield") (param i32) (result i32) (global.set $sum (i32.add (local.get 0) (i32.const 1))) (i32.const 1))
      (func (export "yield-cb") (param i32 i32 i32) (result i32) (call $ret (global.get $sum)) (i32.const 0))
      (func $pump (result i32) (local $r i32)
        (loop $l
          (local.set $r (call $read (global.get $s) (i32.const 0) (i32.const 65536)))
          (if (i32.eq (local.get $r) (i32.const -1)) (then
            (call $join (global.get $s) (global.get $ws))
            (return (i32.or (i32.const 2) (i32.shl (global.get $ws) (i32.const 4))))))
          (global.set $sum (i32.add (global.get $sum) (i32.shr_u (local.get $r) (i32.const 4))))
          (br_if $l (i32.eqz (i32.and (local.get $r) (i32.const 15)))))
        (call $drop (global.get $s))
        (call $ret (global.get $sum))
        (i32.const 0))
      (func (export "eat") (param i32) (result i32)
        (global.set $sum (i32.const 0)) (global.set $s (local.get 0)) (global.set $ws (call $set)) (call $pump))
      (func (export "eat-cb") (param i32 i32 i32) (result i32)
        (call $join (local.get 1) (i32.const 0))
        (global.set $sum (i32.add (global.get $sum) (i32.shr_u (local.get 2) (i32.const 4))))
        (if (result i32) (i32.and (local.get 2) (i32.const 15))
          (then (call $drop (global.get $s)) (call $ret (global.get $sum)) (i32.const 0))
          (else (call $pump)))))
    (type $ST (stream u8))
    (canon task.return (result u32) (core func $ret))
    (canon stream.read $ST async (memory (core memory $memory "mem")) (core func $read))
    (canon stream.drop-readable $ST (core func $drop))
    (canon waitable.join (core func $join))
    (canon waitable-set.new (core func $set))
    (core instance $dm (instantiate $DM (with "" (instance
      (export "mem" (memory $memory "mem")) (export "task.return" (func $ret)) (export "stream.read" (func $read)) (export "stream.drop" (func $drop))
      (export "waitable.join" (func $join)) (export "set.new" (func $set))))))
    (func (export "eager") async (param "x" u32) (result u32) (canon lift (core func $dm "eager") async (callback (core func $dm "yield-cb"))))
    (func (export "yield") async (param "x" u32) (result u32) (canon lift (core func $dm "yield") async (callback (core func $dm "yield-cb"))))
    (func (export "eat") async (param "x" (stream u8)) (result u32) (canon lift (core func $dm "eat") async (callback (core func $dm "eat-cb")))))
'''

# 呼ぶ側が 1 回ごとにすること。32 番地は waitable-set.wait が出来事を書く場所、16 番地は戻り値の場所。
STEPS = {
    "eager": '''
          (drop (call $eager (local.get $x) (i32.const 16)))
          (local.set $x (i32.load (i32.const 16)))''',
    "yield": '''
          (local.set $r (call $yield (local.get $x) (i32.const 16)))
          (local.set $h (i32.shr_u (local.get $r) (i32.const 4)))
          (call $join (local.get $h) (local.get $ws))
          (drop (call $wait (local.get $ws) (i32.const 32)))
          (call $sdrop (local.get $h))
          (local.set $x (i32.load (i32.const 16)))''',
    "stream": '''
          (local.set $r (call $write (local.get $w) (i32.const 65536) (i32.const 65536)))
          (if (i32.eq (local.get $r) (i32.const -1)) (then
            (call $join (local.get $w) (local.get $ws))
            (drop (call $wait (local.get $ws) (i32.const 32)))
            (call $join (local.get $w) (i32.const 0))))''',
}
# ストリームの準備と後始末。x には、相手が受け取ったバイト数を 64 KiB で割ったものを置く。
OPEN = '''
        (local.set $s (call $snew))
        (local.set $w (i32.wrap_i64 (i64.shr_u (local.get $s) (i64.const 32))))
        (local.set $h (i32.shr_u (call $eat (i32.wrap_i64 (local.get $s)) (i32.const 16)) (i32.const 4)))'''
CLOSE = '''
        (call $wdrop (local.get $w))
        (call $join (local.get $h) (local.get $ws))
        (drop (call $wait (local.get $ws) (i32.const 32)))
        (call $sdrop (local.get $h))
        (local.set $x (i32.shr_u (i32.load (i32.const 16)) (i32.const 16)))'''


def component(kind, n):
    stream = kind == "stream"
    return f'''(component{CALLEE}
  (component $C
    (import "eager" (func $eager async (param "x" u32) (result u32)))
    (import "yield" (func $yield async (param "x" u32) (result u32)))
    (import "eat" (func $eat async (param "x" (stream u8)) (result u32)))
    (core module $Memory (memory (export "mem") 16))
    (core instance $memory (instantiate $Memory))
    (core module $CM
      (import "" "mem" (memory 16))
      (import "" "eager" (func $eager (param i32 i32) (result i32)))
      (import "" "yield" (func $yield (param i32 i32) (result i32)))
      (import "" "eat" (func $eat (param i32 i32) (result i32)))
      (import "" "task.return" (func $ret (param i32)))
      (import "" "join" (func $join (param i32 i32)))
      (import "" "set.new" (func $set (result i32)))
      (import "" "wait" (func $wait (param i32 i32) (result i32)))
      (import "" "sdrop" (func $sdrop (param i32)))
      (import "" "stream.new" (func $snew (result i64)))
      (import "" "stream.write" (func $write (param i32 i32 i32) (result i32)))
      (import "" "wdrop" (func $wdrop (param i32)))
      (func (export "run") (param $n i32) (result i32) (local $x i32) (local $r i32) (local $h i32) (local $ws i32) (local $w i32) (local $s i64) (local $i i32)
        (local.set $ws (call $set)){OPEN if stream else ""}
        (loop $l {STEPS[kind]}
          (local.set $i (i32.add (local.get $i) (i32.const 1)))
          (br_if $l (i32.lt_u (local.get $i) (local.get $n)))){CLOSE if stream else ""}
        (if (i32.ne (local.get $x) (local.get $n)) (then (unreachable)))
        (i32.const 0)))
    (type $ST (stream u8))
    (canon lower (func $eager) async (memory (core memory $memory "mem")) (core func $eager'))
    (canon lower (func $yield) async (memory (core memory $memory "mem")) (core func $yield'))
    (canon lower (func $eat) async (memory (core memory $memory "mem")) (core func $eat'))
    (canon task.return (result (result)) (core func $ret))
    (canon waitable.join (core func $join))
    (canon waitable-set.new (core func $set))
    (canon waitable-set.wait (memory (core memory $memory "mem")) (core func $wait))
    (canon subtask.drop (core func $sdrop))
    (canon stream.new $ST (core func $snew))
    (canon stream.write $ST async (memory (core memory $memory "mem")) (core func $write))
    (canon stream.drop-writable $ST (core func $wdrop))
    (core module $Start (import "" "run" (func $run (param i32) (result i32))) (func (export "run") (result i32) (call $run (i32.const {n}))))
    (core instance $cm (instantiate $CM (with "" (instance
      (export "mem" (memory $memory "mem")) (export "eager" (func $eager')) (export "yield" (func $yield')) (export "eat" (func $eat'))
      (export "task.return" (func $ret)) (export "join" (func $join)) (export "set.new" (func $set)) (export "wait" (func $wait)) (export "sdrop" (func $sdrop))
      (export "stream.new" (func $snew)) (export "stream.write" (func $write)) (export "wdrop" (func $wdrop))))))
    (core instance $start (instantiate $Start (with "" (instance (export "run" (func $cm "run"))))))
    (func (export "run") async (result (result)) (canon lift (core func $start "run"))))
  (instance $d (instantiate $D))
  (instance $c (instantiate $C (with "eager" (func $d "eager")) (with "yield" (func $d "yield")) (with "eat" (func $d "eat"))))
  (instance $run (export "run" (func $c "run")))
  (export "wasi:cli/run@0.3.2" (instance $run)))'''


def best(command, runs):
    shortest = float("inf")
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        shortest = min(shortest, time.perf_counter() - start)
    return shortest


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    for tool in ("blood", "clang", "wasm-tools", "wasmtime"):
        if not shutil.which(tool):
            sys.exit(f"{tool} がありません")
    with tempfile.TemporaryDirectory() as directory:
        work = pathlib.Path(directory)
        engine = work / "engine"
        subprocess.run(["blood", "build", "playground.wasm.cli.main", "--release", "--opt", "3", "-o", engine], check=True, cwd=ROOT, stdout=sys.stderr)
        for kind, (n, what) in CASES.items():
            commands = {}
            for count in (n, 1):
                name = work / f"{kind}-{count}"
                wat, wasm, native, cwasm = (name.with_suffix(s) for s in (".wat", ".wasm", ".out", ".cwasm"))
                wat.write_text(component(kind, count))
                subprocess.run(["wasm-tools", "parse", wat, "-o", wasm], check=True)
                subprocess.run([engine, "compile", wasm, native], check=True)
                subprocess.run(["wasmtime", "compile", *FLAGS, wasm, "-o", cwasm], check=True)
                commands[count] = {"blood": [native], "wasmtime": ["wasmtime", "run", "--allow-precompiled", *FLAGS, "-S", "p3", cwasm]}
            ns = {r: (best(commands[n][r], args.runs) - best(commands[1][r], args.runs)) / n * 1e9 for r in commands[n]}
            print(f"{kind:8} blood {ns['blood']:9.1f} ns   wasmtime {ns['wasmtime']:9.1f} ns   {ns['wasmtime'] / ns['blood']:5.1f}x   {what}")


if __name__ == "__main__":
    main()
