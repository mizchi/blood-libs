#!/usr/bin/env python3
"""run と compile が、段を切り替えながら同じ結果を出すかを調べる。

コアとコンポーネントを 1 つずつ、初回用の版、裏で最適化した版、単体の実行ファイルで動かす。
初回の変換に対応した環境では、Clang での作り直しに逃げていないことも確かめる。
clang と wasm-tools を PATH に入れておく。
"""
import argparse, os, pathlib, platform, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
CORE = """(module
  (import "wasi_snapshot_preview1" "fd_write" (func $write (param i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 1)
  (table 1 funcref)
  (elem (i32.const 0) $factorial)
  (type $f (func (param i64) (result i64)))
  (data (i32.const 0) "\\10\\00\\00\\00\\0a\\00\\00\\00")
  (data (i32.const 16) "         \\0a")
  (func $factorial (type $f)
    (if (result i64) (i64.eqz (local.get 0)) (then (i64.const 1)) (else
      (i64.mul (local.get 0) (call_indirect (type $f) (i64.sub (local.get 0) (i64.const 1)) (i32.const 0))))))
  (func (export "_start") (local $n i64) (local $at i32)
    (local.set $n (call $factorial (i64.const 12)))
    (local.set $at (i32.const 25))
    (loop $digit
      (local.set $at (i32.sub (local.get $at) (i32.const 1)))
      (i64.store8 (local.get $at) (i64.add (i64.rem_u (local.get $n) (i64.const 10)) (i64.const 48)))
      (local.set $n (i64.div_u (local.get $n) (i64.const 10)))
      (br_if $digit (i64.ne (local.get $n) (i64.const 0))))
    (drop (call $write (i32.const 1) (i32.const 0) (i32.const 1) (i32.const 8)))))
"""

parser = argparse.ArgumentParser()
parser.add_argument("--wasm", required=True, type=pathlib.Path, help="ビルド済みの playground.wasm.cli.main")
args = parser.parse_args()
tool = args.wasm.resolve()
arm = platform.machine() in ("aarch64", "arm64")
failed = 0

with tempfile.TemporaryDirectory() as scratch:
    work = pathlib.Path(scratch)
    cache = work / "cache"
    (work / "core.wat").write_text(CORE)

    def check(label, command, want, notice="", tier=""):
        """notice は、標準エラーに出てよい唯一の文。"""
        global failed
        env = {**os.environ, "BLOOD_WASM_CACHE": str(cache), "BLOOD_WASM_TIER": tier}
        done = subprocess.run([str(c) for c in command], capture_output=True, text=True, errors="replace", timeout=300, env=env)
        good = (done.returncode, done.stdout, done.stderr.strip()) == (0, want, notice)
        failed += not good
        print(f"{label}: " + ("passed" if good else f"exit {done.returncode} {done.stdout[-300:]!r} {done.stderr[-2000:]}"), flush=True)

    for name, source, want in (("core", work / "core.wat", "479001600\n"),
                               ("component", ROOT / "examples" / "shout.wat", "HELLO, COMPONENT MODEL!\n")):
        wasm = work / f"{name}.wasm"
        subprocess.run(["wasm-tools", "parse", source, "-o", wasm], check=True)
        check(f"{name} 初回用の版", [tool, "run", wasm], want, tier="quick")
        before = set(cache.iterdir())
        check(f"{name} 初回用の版の使い回し", [tool, "run", wasm], want, tier="quick")
        check(f"{name} 裏で最適化しながら", [tool, "run", wasm], want)
        # 最適化した版は、名前がハッシュだけのファイルになる。
        limit = time.monotonic() + 120
        while not (best := [p for p in set(cache.iterdir()) - before if len(p.name) == 64]) and time.monotonic() < limit:
            time.sleep(0.2)
        if best:
            check(f"{name} 最適化した版", [tool, "run", wasm], want)
        else:
            failed += 1
            print(f"{name} 最適化した版: 120 秒待ってもできない")
        # AArch64 では、コンポーネントの受け渡しをする関数を 1 つのファイルに収められない。
        notice = "using Clang: adapters cannot be put in one file on AArch64" if arm and name == "component" else ""
        for tier, label in (("quick", "初回用の実行ファイル"), ("", "最適化した実行ファイル")):
            out = work / f"{name}{tier}"
            check(f"{name} {label}を作る", [tool, "compile", wasm, out], "", notice if tier else "", tier)
            check(f"{name} {label}", [out], want)
sys.exit(bool(failed))
