#!/usr/bin/env python3
"""Wasm ランタイムを、Sightglass の同じ .wasm で比べる。

wasm.py [PATTERN]
    PATTERN（正規表現）に合うベンチマークを、blood 版と PATH にあるランタイムで順に走らせる。
    --first なら、初めて見る .wasm を渡してからプログラムが終わるまでの時間を、Wasmtime と比べる。
    --recorded なら、初回の実行の記録に合わせて最適化した版も並べる。

../bytecodealliance/sightglass を clone し、clang、wasm-tools、wasm-merge（binaryen）を PATH に入れておく。
計測区間は .wasm 自身が bench.start と bench.end で決める。どちらも同じ時計を先に合成しておくので、
ランタイムごとの差は入らない。コンパイルは区間の外で済ませ、別に記録する。
"""
import argparse, concurrent.futures, json, math, os, pathlib, re, shutil, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]

# {in} は .wasm、{out} はコンパイル結果。
KNOWN = {
    "wasmtime": (["wasmtime compile -O opt-level=2 {in} -o {out}"], "wasmtime run --allow-precompiled --dir . {out}"),
    "wasmer": (["wasmer compile {in} -o {out}"], "wasmer run --dir . {out}"),
    "wasmedge": (["wasmedge compile --optimize 3 {in} {out}.so"], "wasmedge run --run-mode aot --dir .:. {out}.so"),
    "wamr": (["wamrc -o {out}.aot --opt-level=3 {in}"], "iwasm --dir=. {out}.aot"),
    "wavm": (["wavm compile --enable all {in} {out}"], "wavm run --precompiled --mount-root . --enable all {out}"),
}
# キャッシュを使わず、.wasm から直接走らせる。
FIRST = {
    "wasmtime": "wasmtime run -C cache=n --dir . {in}",
    "winch": "wasmtime run -C cache=n -C compiler=winch --dir . {in}",
}
COMPONENTS = {"blood", "recorded", "wasmtime"}
RANDOM = "長さや反復回数を乱数で決めるので、実行ごとに仕事量が変わる"
SKIP = {
    "noop": "何もしない",
    "shootout-nestedloop": "最適化で計算が丸ごと消える",
    "shootout-ackermann": "同じ呼び出しの繰り返しなので、最適化で 1 回分にまとまる",
    **{f"libsodium-{n}": RANDOM for n in (
        "aead_aegis128l", "aead_aegis256", "box_easy2", "box_seal", "codecs", "core_ed25519", "metamorphic",
        "secretbox_easy2", "secretstream_xchacha20poly1305", "sodium_utils", "xchacha20")},
    "libsodium-box8": "乱数で壊したはずの 1 バイトが元と同じになると、テスト自身が失敗する（どのランタイムでも数百回に 1 回）",
}

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("pattern", nargs="?", default="^shootout-")
parser.add_argument("--sightglass", type=pathlib.Path, default=ROOT.parent / "bytecodealliance" / "sightglass")
parser.add_argument("--only", action="append", help="比べるランタイム。既定は見つかったものすべて")
parser.add_argument("--first", action="store_true", help="初回の実行にかかる時間を測る")
parser.add_argument("--recorded", action="store_true", help="初回の実行の記録に合わせて最適化した版も測る")
parser.add_argument("--runs", type=int, default=9)
parser.add_argument("--jobs", type=int, default=2, help="並列にコンパイルする数。実行は常に 1 つずつ")
parser.add_argument("--work", type=pathlib.Path, default=ROOT / "dist" / "wasm-bench", help="変換とコンパイルの結果を残す場所")
parser.add_argument("--timeout", type=float, default=120)
args = parser.parse_args()


def need(tool, hint):
    if not shutil.which(tool):
        sys.exit(f"{tool} がありません: {hint}")


def call(command, **options):
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True, errors="replace", **options)
    if done.returncode:
        raise RuntimeError((done.stderr.strip() or done.stdout.strip() or f"exit {done.returncode}")[-300:])


def prepare(name, source):
    """計測用の時計を合成する。"""
    out = args.work / "input" / f"{name}.wasm"
    if out.exists() and out.stat().st_mtime > source.stat().st_mtime:
        return out
    timer = "wasm_timer_component" if component(source) else "wasm_timer"
    # コンポーネントの合成は、インポート名とファイル名が同じものを結ぶ。
    clock = args.work / "bench.wasm"
    call(["wasm-tools", "parse", ROOT / "bench" / f"{timer}.wat", "-o", clock])
    if component(source):
        call(["wasm-tools", "compose", source, "-d", clock, "-o", out])
    else:
        features = "simd bulk-memory bulk-memory-opt mutable-globals sign-ext nontrapping-float-to-int multivalue reference-types tail-call relaxed-simd"
        call(["wasm-merge", *(f"--enable-{f}" for f in features.split()), source, "main", clock, "bench", "-o", out])
    clock.unlink()
    return out


def component(path):
    with open(path, "rb") as f:
        return f.read(8)[4:] == b"\x0d\0\1\0"


def fill(command, name, runtime):
    places = {"in": args.work / "input" / f"{name}.wasm", "out": args.work / runtime / name}
    return [re.sub(r"\{(in|out)\}", lambda m: str(places[m[1]]), part) for part in command.split()]


def build(job):
    name, runtime = job
    out = args.work / runtime / name
    stamp = out.with_name(name + ".seconds")
    if stamp.exists():
        return job, {"compile_s": float(stamp.read_text())}
    if component(args.work / "input" / f"{name}.wasm") and runtime not in COMPONENTS:
        return job, {"error": "コンポーネント非対応"}
    start = time.perf_counter()
    try:
        if runtime == "recorded":
            # 作るのにかかった時間には、記録を取る実行も入る。
            count, record, source = out.with_name(name + ".count"), out.with_name(name + ".counts"), args.work / "input" / f"{name}.wasm"
            call([engine, "compile", source, count], env={**os.environ, "BLOOD_WASM_TIER": "count"})
            got = run(name, [count], WASM_COUNTS=str(record))
            if "error" in got or not record.exists() or not record.stat().st_size:
                return job, {"error": "record: " + got.get("error", "回数を数えられない環境")}
            call([engine, "compile", source, out, record], timeout=1800, env={**os.environ, "BLOOD_WASM_TIER": ""})
        for command in runtimes[runtime][0]:
            call(fill(command, name, runtime), timeout=1800)
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        return job, {"error": "compile: " + str(e)}
    seconds = time.perf_counter() - start
    stamp.write_text(str(seconds))
    return job, {"compile_s": seconds}


def run(name, command, **environment):
    source = sources[name]
    start = time.perf_counter()
    try:
        done = subprocess.run(command, cwd=source.parent, env={**os.environ, "WASM_DIRS": ".", **environment},
                              capture_output=True, timeout=args.timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    wall = time.perf_counter() - start
    found = re.findall(rb"bench: (\d+)", done.stderr)
    if done.returncode or not found:
        return {"error": (done.stderr or done.stdout)[-200:].decode(errors="replace").strip() or f"exit {done.returncode}"}
    for want in (source.with_name(source.stem + ".stdout.expected"), source.with_name("default.stdout.expected")):
        if want.exists():
            if want.read_bytes().split() != done.stdout.split():
                return {"error": "出力が違う"}
            break
    return {"ms": sum(map(int, found)) / 1e6, "wall_ms": wall * 1e3}


def first_runs():
    """入力ごとの結果だけを毎回消して測る。使い回す台は、数えない 1 回目で作らせる。"""
    cache = args.work / "first"
    shutil.rmtree(cache, ignore_errors=True)
    commands = {"blood": f"{engine} run --dir . {{in}}"} | (FIRST if shutil.which("wasmtime") else {})
    print(f"{'最小値 ms':32}" + "".join(f"{c:>12}" for c in commands))
    totals = dict.fromkeys(commands, 0)
    for name in sources:
        best = dict.fromkeys(commands, math.inf)
        for k in range(args.runs + 1):
            for c, command in commands.items():
                # at- は、入力を読まずに結果を引くためのリンク。
                for old in [*cache.glob("*.quick*"), *cache.glob("at-*")]:
                    old.unlink()
                got = run(name, fill(command, name, c), BLOOD_WASM_TIER="quick", BLOOD_WASM_CACHE=str(cache))
                if "error" in got and k == 0:
                    print(f"! {name} {c}: {got['error'][:200]}")
                elif k > 0:
                    best[c] = min(best[c], got.get("wall_ms", math.inf))
        print(f"{name:34}" + "".join(f"{ms:12.1f}" if ms < math.inf else f"{'—':>12}" for ms in best.values()), flush=True)
        if max(best.values()) < math.inf:
            totals = {c: totals[c] + best[c] for c in commands}
    print(f"{'全部で動いたものの合計':25}" + "".join(f"{ms:12.1f}" for ms in totals.values()))


sources = {}
for path in sorted((args.sightglass / "benchmarks").glob("*/*.wasm")):
    name = path.parent.name if path.stem == "benchmark" else path.stem
    if re.search(args.pattern, name):
        if name in SKIP:
            print(f"除外 {name}: {SKIP[name]}")
        else:
            sources[name] = path.resolve()
if not sources:
    sys.exit(f"{args.sightglass} に、{args.pattern} に合うベンチマークがありません")
need("wasm-tools", "cargo install wasm-tools")
need("wasm-merge", "npm install -g binaryen")

args.work = args.work.resolve()
args.work.mkdir(parents=True, exist_ok=True)
engine = args.work / "engine"
subprocess.run(["blood", "build", "blood_libs.wasm.main", "--release", "--opt", "3", "-o", engine], check=True, cwd=ROOT, stdout=sys.stderr)
if args.first:
    (args.work / "input").mkdir(exist_ok=True)
    for name, source in sources.items():
        prepare(name, source)
    first_runs()
    sys.exit()
runtimes = {"blood": ([f"{engine} compile {{in}} {{out}}"], "{out}")}
if args.recorded:
    runtimes["recorded"] = ([], "{out}")
runtimes |= {k: v for k, v in KNOWN.items() if all(shutil.which(c.split()[0]) for c in [*v[0], v[1]])}
if args.only:
    runtimes = {k: v for k, v in runtimes.items() if k in args.only}
for directory in ["input", *runtimes]:
    (args.work / directory).mkdir(exist_ok=True)
# エンジンは変わりやすいので毎回コンパイルする。ほかのランタイムの結果は残す。
for mine in {"blood", "recorded"} & {*runtimes}:
    shutil.rmtree(args.work / mine)
    (args.work / mine).mkdir()

for name, source in sources.items():
    prepare(name, source)
table = {n: {} for n in sources}
with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
    for (name, runtime), cell in pool.map(build, [(n, r) for n in sources for r in runtimes]):
        table[name][runtime] = cell
for name in sources:
    # 温度や周波数の偏りが 1 つのランタイムに乗らないよう、交互に走らせる。
    for _ in range(args.runs):
        for runtime in runtimes:
            cell = table[name][runtime]
            if "error" not in cell:
                got = run(name, fill(runtimes[runtime][1], name, runtime))
                cell.update({k: min(v, cell.get(k, math.inf)) if k != "error" else v for k, v in got.items()})

first = next(iter(runtimes))
print(f"{'最小値 ms':32}" + "".join(f"{r:>17}" for r in runtimes))
ratios = {r: [] for r in runtimes}
for name, cells in table.items():
    row = f"{name:34}"
    for r, cell in cells.items():
        if "error" in cell:
            row += f"{'—':>17}"
        elif r == first or "error" in cells[first]:
            row += f"{cell['ms']:17.2f}"
        else:
            ratio = cell["ms"] / cells[first]["ms"]
            ratios[r].append(ratio)
            row += f"{cell['ms']:10.2f} {ratio:5.2f}x"
    print(row)
for r, xs in ratios.items():
    if xs:
        mean = math.exp(sum(map(math.log, xs)) / len(xs))
        print(f"{r}: 所要時間の幾何平均は {first} の {mean:.3f} 倍（{len(xs)} 本、うち {sum(x < 1 for x in xs)} 本は {r} が速い）")
for name, cells in table.items():
    for r, cell in cells.items():
        if "error" in cell:
            print(f"! {name} {r}: {cell['error'][:200]}")
(args.work / "result.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
