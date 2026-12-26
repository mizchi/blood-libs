#!/usr/bin/env python3
"""memory.copy・memory.fill・memory.init の結果を、いろいろな大きさ・ずれ・重なりで、Python のモデルと比べる。

短いコピーはその場に展開し、長いものは x86-64 の Linux では自前の関数で行う（wasm_libc.blood）。大きな範囲を 0 で
埋めるときは、一度も触っていないページを飛ばす（wasm_runtime.blood の zero_pages）。どちらも、広げた直後のメモリ、
まばらに触ったメモリ、埋め直すメモリで確かめる。
"""
import argparse, os, pathlib, platform, random, resource, subprocess, sys, tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--wasm", required=True, help="wasm コマンドの場所")
parser.add_argument("--seed", type=int, default=1)
args = parser.parse_args()
random.seed(args.seed)
tool = pathlib.Path(args.wasm).resolve()
COPY, FILL, DUMP, GROW, INIT, CONSTANT, STOP = range(7)
PAGE = 65536
# 先頭は短いもの、TABLE は命令の並び、その先は長いもの。
SMALL, TABLE, LARGE = 16384, 2 * PAGE, 16 * PAGE
SEGMENT = random.randbytes(5000)
# 大きさが定数のときは、別の展開になる。
CONSTANTS = [1, 2, 3, 4, 7, 8, 9, 12, 16, 17, 24, 31, 32, 33, 40, 63, 64, 65, 100, 128, 129, 200, 256, 257, 500, 1000]

ops = []
memory = bytearray(64 * PAGE)
expected = []


def add(kind, d=0, s=0, n=0):
    ops.append((kind, d, s, n))
    if kind == COPY:
        memory[d:d + n] = bytes(memory[s:s + n])
    elif kind == CONSTANT:
        size = CONSTANTS[n]
        memory[d:d + size] = bytes(memory[s:s + size])
    elif kind == FILL:
        memory[d:d + n] = bytes([s & 255]) * n
    elif kind == INIT:
        memory[d:d + n] = SEGMENT[s:s + n]
    elif kind == GROW:
        memory.extend(bytes(n * PAGE))
    elif kind == DUMP:
        expected.append(bytes(memory[d:d + n]))


def place(low, high, n): return random.randrange(low, high - n + 1)


def near(low, high, n, at):
    """at の近くで、多くは重なる位置。"""
    return min(max(at + random.randint(-n - 2, n + 2), low), high - n)


def touch(low, high):
    """ページ（4 KiB か 2 MiB）の境目の前後に、少しだけ書く。"""
    size = random.choice((4096, 2 << 20))
    edge = random.randrange(low // size + 1, -(-high // size)) * size
    n = random.randrange(1, 3000)
    add(INIT, edge - random.choice((0, n // 2, n)), random.randrange(2000), n)


def shuffle():
    add(INIT, place(0, SMALL, 5000), 0, 5000)


# 短いもの。すべての長さを、ずれと重なりを変えて試す。
for n in range(0, 600):
    if n % 8 == 0:
        shuffle()
    for _ in range(3):
        s = place(0, SMALL, n)
        add(COPY, near(0, SMALL, n, s), s, n)
        add(FILL, place(0, SMALL, n), random.randrange(1 << 16), n)
    k = n % len(CONSTANTS)
    s = place(0, SMALL, CONSTANTS[k])
    add(CONSTANT, near(0, SMALL, CONSTANTS[k], s), s, k)
    s = place(0, 5000, n)
    add(INIT, place(0, SMALL, n), s, n)
    if n % 4 == 3:
        add(DUMP, 0, 0, SMALL)
# まだ触っていない領域を、所々だけ触ってから 0 で埋める。先頭の 4 MiB は小さいページ、その先は大きいページになる。
top = len(memory)
for _ in range(60):
    for _ in range(6):
        touch(LARGE, top)
    n = random.randrange(1 << 20, top - LARGE)
    add(FILL, place(LARGE, top, n), 0, n)
add(DUMP, LARGE, 0, top - LARGE)
# 長いもの。
for n in (700, 1024, 4000, 4096, 4097, 30_000, 262_144, 1_000_001, (1 << 20) - 1, 1 << 20, (1 << 20) + 77, 2_500_000):
    for _ in range(3):
        for _ in range(8):
            add(INIT, place(LARGE, top, 5000), 0, 5000)
        s = place(LARGE, top, n)
        add(COPY, near(LARGE, top, n, s), s, n)
        # 少しだけずらした、前後どちらへの写し。
        s = place(LARGE + 64, top - 64, n)
        add(COPY, s + random.choice((-64, -33, -8, -1, 1, 8, 33, 64)), s, n)
        add(FILL, place(LARGE, top, n), random.choice((0, 0, 255, 7)), n)
    add(DUMP, LARGE, 0, top - LARGE)
# 広げたばかりの領域を、触る前、少し触った後、全部触った後に 0 で埋める。
for _ in range(3):
    low = len(memory)
    add(GROW, n=128)
    high = len(memory)
    for _ in range(12):
        for _ in range(3):
            touch(low, high)
        n = random.randrange(1 << 20, high - low)
        add(FILL, place(low, high, n), 0, n)
        touch(low, high)
    add(DUMP, low, 0, high - low)
    add(FILL, low, 9, high - low)
    for n in (2 << 20, 3 << 20, 1 << 20):
        d = place(low, high - n, n)
        for shift in (0, n // 2, n, 0):
            add(FILL, d + shift, 0, n)
            add(INIT, place(low, high, 3000), 0, 3000)
    add(DUMP, low, 0, high - low)
add(STOP)


def escape(data): return "".join(f"\\{b:02x}" for b in data)


cases = "".join(
    f"\n        (block $next{k} (br_if $next{k} (i32.ne (local.get $n) (i32.const {k})))"
    f" (memory.copy (local.get $d) (local.get $s) (i32.const {size})))" for k, size in enumerate(CONSTANTS))
table = b"".join(v.to_bytes(4, "little") for op in ops for v in op)
assert TABLE + len(table) <= LARGE
text = f"""(module
  (import "wasi_snapshot_preview1" "fd_write" (func $write (param i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 64 4096)
  (data (i32.const {TABLE}) "{escape(table)}")
  (data $segment "{escape(SEGMENT)}")
  (func $dump (param $at i32) (param $n i32)
    ;; 書き出しに使う 16 バイトは、並びのすぐ前に置く。
    (loop $more
      (i32.store (i32.const {TABLE - 16}) (local.get $at))
      (i32.store (i32.const {TABLE - 12}) (local.get $n))
      (if (call $write (i32.const 1) (i32.const {TABLE - 16}) (i32.const 1) (i32.const {TABLE - 8})) (then unreachable))
      (local.set $at (i32.add (local.get $at) (i32.load (i32.const {TABLE - 8}))))
      (br_if $more (local.tee $n (i32.sub (local.get $n) (i32.load (i32.const {TABLE - 8})))))))
  (func (export "_start") (local $p i32) (local $d i32) (local $s i32) (local $n i32)
    (local.set $p (i32.const {TABLE}))
    (loop $next
      (local.set $d (i32.load offset=4 (local.get $p)))
      (local.set $s (i32.load offset=8 (local.get $p)))
      (local.set $n (i32.load offset=12 (local.get $p)))
      (block $done
        (block $constant (block $init (block $grow (block $dump (block $fill (block $copy
          (br_table $copy $fill $dump $grow $init $constant $done (i32.load (local.get $p))))
          (memory.copy (local.get $d) (local.get $s) (local.get $n)) (br $done))
          (memory.fill (local.get $d) (local.get $s) (local.get $n)) (br $done))
          (call $dump (local.get $d) (local.get $n)) (br $done))
          (if (i32.eq (memory.grow (local.get $n)) (i32.const -1)) (then unreachable)) (br $done))
          (memory.init $segment (local.get $d) (local.get $s) (local.get $n)) (br $done)){cases})
      (local.set $p (i32.add (local.get $p) (i32.const 16)))
      (br_if $next (i32.ne (i32.load (i32.sub (local.get $p) (i32.const 16))) (i32.const {STOP}))))))
"""

want = b"".join(expected)
failed = 0
# 自前の libc を使うはずの環境か。最適化した版では、CPU に初回用の機械語の命令がどれも要る（wasm_mix.blood の FEATURES）。
own = {}
if sys.platform == "linux" and platform.machine() == "x86_64":
    flags = pathlib.Path("/proc/cpuinfo").read_text().split("flags", 1)[1].split("\n", 1)[0].split()
    modern = {"avx2", "bmi2", "abm", "popcnt", "fma"} <= set(flags)
    own = {"最適化した版": modern, "初回用の版": modern, "数える版": modern, "ファイルを開けないとき": modern}
with tempfile.TemporaryDirectory() as where:
    work = pathlib.Path(where)
    (work / "bulk.wat").write_text(text)
    subprocess.run(["wasm-tools", "parse", work / "bulk.wat", "-o", work / "bulk.wasm"], check=True)
    versions = [("最適化した版", {}, None), ("初回用の版", {"BLOOD_WASM_TIER": "quick"}, None)]
    if sys.platform == "linux":
        # 引数を足すと、libc の関数を使う版になる。ファイルを開けないときは、触ったかどうかを調べられない。
        versions += [("libc を使う版", {"BLOOD_WASM_CFLAGS": "-DOTHER"}, None), ("ファイルを開けないとき", {}, 3)]
        if platform.machine() == "x86_64":
            versions += [("数える版", {"BLOOD_WASM_TIER": "count"}, None), ("置き場所に書けないとき", {"BLOOD_WASM_CACHE": "/proc/none"}, None)]
    for name, env, files in versions:
        binary = work / "bulk"
        subprocess.run([tool, "compile", work / "bulk.wasm", binary], env={**os.environ, **env}, check=True)
        limit = (lambda: resource.setrlimit(resource.RLIMIT_NOFILE, (files, files))) if files else None
        done = subprocess.run([binary], stdin=subprocess.DEVNULL, capture_output=True, preexec_fn=limit)
        got, problem = done.stdout, ""
        if done.returncode or done.stderr:
            problem = f"終了コード {done.returncode} {done.stderr.decode()}"
        elif got != want:
            at = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
            for k, part in enumerate(expected):
                if at < len(part):
                    break
                at -= len(part)
            index = [i for i, op in enumerate(ops) if op[0] == DUMP][k]
            problem = f"{k} 回目の書き出し（命令 {index}）の {ops[index][1] + at} 番地が違う"
        elif own and own.get(name, False) == (b"GLIBC_TUNABLES" in binary.read_bytes()):
            problem = "使う libc が違う"
        failed += bool(problem)
        print(f"{name}: {problem or 'passed'}")
print(f"{len(ops)} 回の操作、{len(expected)} 回の比較")
sys.exit(bool(failed))
