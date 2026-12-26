#!/usr/bin/env python3
"""WebAssembly の公式テスト（.wast）を実行し、ファイルごとに成否と未対応の数を数える。

ファイルを省くと、../webassembly に置いた testsuite と component-model の全テストを走らせる。
blood、clang、wasm-tools を PATH に入れておく。
"""
import argparse, concurrent.futures, os, pathlib, platform, re, subprocess, sys, tempfile

SUITES = pathlib.Path(__file__).resolve().parents[3] / "webassembly"
DEFAULT = ["testsuite/*.wast", "testsuite/proposals/wide-arithmetic/*.wast",
           "component-model/test/*/*.wast"]

parser = argparse.ArgumentParser()
parser.add_argument("--tool", type=pathlib.Path, help="ビルド済みの blood_libs.wasm.wast.main")
parser.add_argument("--out", type=pathlib.Path, help="生成した C を残す場所")
parser.add_argument("--opt", default="1")
parser.add_argument("--ordered", action="store_true", help="定数の表を使う経路を試す")
parser.add_argument("--fast", action="store_true", help="C を経ずに機械語を作る経路を試す")
parser.add_argument("--count", action="store_true", help="--fast で実行回数も数え、数えるのを頻繁に止めたり再開したりする")
parser.add_argument("--mixed", choices=["odd", "even"], help="関数を 1 つおきに、C を経ない機械語にして混ぜる")
parser.add_argument("--arm", action="store_true", help="AArch64 の Linux 向けに作り、qemu-aarch64-static で動かす")
parser.add_argument("--strict", action="store_true", help="結果を使わない読み込みも必ず停止させる")
parser.add_argument("--jobs", type=int, default=os.cpu_count())
parser.add_argument("--quiet", action="store_true")
parser.add_argument("files", nargs="*", type=pathlib.Path)
args = parser.parse_args()
files = args.files or [f for pattern in DEFAULT for f in SUITES.glob(pattern)]
if not files:
    sys.exit(f"{SUITES} に WebAssembly/testsuite と WebAssembly/component-model を clone してください")
if args.ordered or args.mixed:
    # 定数の表は、全モジュールの初期化が済むまで関数を呼ばないことが前提。
    # この 2 つは初期化の合間に呼んで表の変化を見るので、前提に合わない。
    skipped = [f for f in files if f.stem in ("elem", "linking0")]
    files = [f for f in files if f not in skipped]
    print("定数の表の対象外:", ", ".join(f.stem for f in skipped))
scratch = tempfile.TemporaryDirectory()
args.out = args.out or pathlib.Path(scratch.name)
if not args.tool:
    args.tool = pathlib.Path(scratch.name) / "wast"
    subprocess.run(["blood", "build", "blood_libs.wasm.wast.main", "--release", "-o", args.tool], check=True,
                   cwd=pathlib.Path(__file__).resolve().parents[2], stdout=sys.stderr)

FLAGS = ["-x", "c", "-std=gnu11", "-w", "-ffp-contract=off", "-fwrapv", "-fno-math-errno", "-DHARNESS", "-fno-optimize-sibling-calls"]
ARM = args.arm or platform.machine() in ("aarch64", "arm64")
# SIMD への詰め込み方は、wasm_engine.blood の native と同じ。
FLAGS += ["-mllvm", "-slp-max-reg-size=128"] if ARM else ["-mllvm", "-slp-max-reg-size=512", "-mllvm", "-slp-threshold=4"]
if args.arm:
    FLAGS += ["--target=aarch64-linux-gnu", "-mcpu=apple-m1", "-static"]
elif ARM:
    FLAGS += ["-mcpu=native"]
else:
    FLAGS += ["-march=native", "-fno-pie", "-no-pie"]
RUNNER = ["qemu-aarch64-static"] if args.arm else []
if args.count and (ARM or args.ordered):
    parser.error("--count は x86-64 だけで使え、--arm や --ordered とは組み合わせられない")
if args.count:
    args.fast = True
    FLAGS += ["-DCOUNT_US=20", "-DCOUNT_GROWTH=1", "-DCOUNT_OFTEN=1"]
if args.mixed and (ARM or args.ordered or args.fast):
    parser.error("--mixed は x86-64 だけで使え、ほかの経路とは組み合わせられない")
if args.mixed:
    FLAGS += ["-DPART=0"]
if args.fast or args.mixed:
    # 機械語が前提にするレジスタを空けるか、固定番地に塊を置く。どちらも wasm_first.blood の台と同じ。
    FLAGS += ["-DNULL_ENTRY"] + (["-ffixed-x27", "-ffixed-x28"] if ARM else [
        "-Wl,--section-start=.wasm_state=0x10000000,--section-start=.wasm_pool=0x18000000,"
        "--section-start=.wasm_code=0x20000000,--section-start=.wasm_high=0x100000000000"])
MODE = ["ordered"] if args.ordered else [args.mixed] if args.mixed else ["arm" if ARM else "count" if args.count else "fast"] if args.fast else []


def run(command, **options):
    return subprocess.run([str(c) for c in command], capture_output=True, text=True, errors="replace", **options)


def test(path):
    # 別のディレクトリに同じ名前のファイルがある。
    work = args.out / path.resolve().parent.name / path.stem
    work.mkdir(parents=True, exist_ok=True)
    json = work / "script.json"
    done = run(["wasm-tools", "json-from-wast", path.resolve(), "-o", json, "--wasm-dir", work])
    if done.returncode:
        return path.stem, 0, 0, 0, "wasm-tools: " + done.stderr.strip().splitlines()[0]
    done = run([args.tool, json, work, work / "script.c", *MODE])
    if done.returncode:
        return path.stem, 0, 1, 0, "translate: " + (done.stderr or done.stdout).strip()[-400:]
    passed, failed, skipped = map(int, re.findall(r"static: (\d+) passed, (\d+) failed, (\d+) skipped", done.stdout)[0])
    notes = [l for l in done.stdout.splitlines() if not l.startswith("static:") and "skip:" not in l]
    built = run([os.environ.get("BLOOD_CC", "clang"), *FLAGS, *(["-DSTRICT"] if args.strict else []),
                 f"-O{args.opt}", work / "script.c", "-o", work / "script", "-lm"])
    if built.returncode:
        return path.stem, passed, failed + 1, skipped, "clang: " + "\n".join(built.stderr.splitlines()[:6])
    try:
        ran = run([*RUNNER, work / "script"], timeout=60)
    except subprocess.TimeoutExpired:
        return path.stem, passed, failed + 1, skipped, "timeout"
    tally = re.findall(r"(\d+) passed, (\d+) failed", ran.stdout)
    if not tally:
        return path.stem, passed, failed + 1, skipped, f"exit {ran.returncode}: " + (ran.stdout + ran.stderr)[-300:]
    notes += [l for l in ran.stdout.splitlines() if l.startswith("line")]
    return path.stem, passed + int(tally[-1][0]), failed + int(tally[-1][1]), skipped, "\n".join(notes[:12])


totals = [0, 0, 0]
with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
    for name, passed, failed, skipped, note in pool.map(test, sorted(files)):
        totals = [totals[0] + passed, totals[1] + failed, totals[2] + skipped]
        if failed or note or not args.quiet:
            print(f"{name}: {passed} passed, {failed} failed, {skipped} skipped" + ("\n    " + note.replace("\n", "\n    ") if note else ""))
print(f"total: {totals[0]} passed, {totals[1]} failed, {totals[2]} skipped")
sys.exit(totals[1] != 0)
