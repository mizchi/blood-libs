#!/usr/bin/env python3
"""WASI の層を調べる。

preview1 と 0.3 は公式の wasi-testsuite を実行する。0.2 には公式のスイートがないので、
wasip2.rs を wasm32-wasip2 とネイティブの両方でビルドし、出力と終了コードを比べる。
0.3 のうち sockets と http は未対応なので、実行せずに数だけを示す。
0.3 はさらに、wasip3/ のプログラムで量の多い読み書きと同時実行を調べる。
../webassembly/wasi-testsuite（prod/testsuite-base ブランチ）、clang、rustc、cargo を使う。
"""
import argparse, concurrent.futures, json, os, pathlib, random, select, shlex, shutil, struct, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SUITE = ROOT.parent / "webassembly" / "wasi-testsuite" / "tests"

parser = argparse.ArgumentParser()
parser.add_argument("--wasm", required=True, type=pathlib.Path, help="ビルド済みの blood_libs.wasm.main")
parser.add_argument("--only", default="", help="名前にこの文字列を含むテストだけを実行する")
parser.add_argument("--quick", action="store_true", help="C を経ずに機械語を作る段だけを試す")
parser.add_argument("--count", action="store_true", help="--quick で実行回数も数える。計時のシグナルが待ち時間を乱さないかも試す")
parser.add_argument("--run", action="store_true", help="compile の代わりに run を使う。初回用の段だけを試す")
parser.add_argument("--mixed", action="store_true", help="でたらめな記録を渡し、一部の関数だけを C にして、残りの機械語と混ぜる。x86-64 Linux だけ")
parser.add_argument("--jobs", type=int, default=os.cpu_count())
args = parser.parse_args()
if args.count + args.run + args.mixed > 1:
    parser.error("--count と --run と --mixed は組み合わせられない")
if args.mixed and args.quick:
    parser.error("--mixed は --quick と組み合わせられない")
args.quick |= args.count
tool = args.wasm.resolve()
scratch = tempfile.TemporaryDirectory()
work = pathlib.Path(scratch.name)


def run(command, **options):
    return subprocess.run([str(c) for c in command], capture_output=True, timeout=300, **options)


def compile(source, binary, **env):
    """失敗したら、その理由を返す。"""
    if args.run:
        # 実行ファイルの代わりに、環境変数で受け取った設定を引数に直して run を呼ぶものを置く。
        keep = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "QEMU_LD_PREFIX") or k.startswith("BLOOD_")}
        lines = [f"export {k}={shlex.quote(v)}" for k, v in {**keep, "BLOOD_WASM_TIER": "quick"}.items()]
        binary.write_text("\n".join([
            "#!/bin/sh", f'set -- {shlex.quote(str(source))} "$@"',
            'if [ -n "$WASM_DIRS" ]; then set -- --dir "$WASM_DIRS" "$@"; fi',
            "IFS=,", 'for name in $WASM_ENV; do set -- --env "$name" "$@"; done', *lines,
            f'exec {shlex.quote(str(tool))} run "$@"', ""]))
        binary.chmod(0o755)
        return None
    if args.mixed:
        return mix(source, binary, env)
    built = run([tool, "compile", source, binary], env={**os.environ, **env, "BLOOD_WASM_TIER": "count" if args.count else "quick" if args.quick else ""})
    # 速い段が対象外と判断すると Clang だけで作り直すので、試したことにならない。
    if built.returncode or args.quick and built.stderr:
        return "compile: " + built.stderr.decode(errors="replace")[-300:]
    return None


def mix(source, binary, env):
    """記録の回数をでたらめに書き換えて作る。連続する何関数かずつが、よく動いたことになったり、動かなかったことになったりする。"""
    counts = binary.with_name(binary.name + ".counts")
    counting = run([tool, "compile", source, binary], env={**os.environ, "BLOOD_WASM_TIER": "count"})
    if counting.returncode or counting.stderr:
        return "compile: " + counting.stderr.decode(errors="replace")[-300:]
    # 記録の長さと目印だけが要る。どう終わってもよいが、テストの外のファイルには触らせない。
    try:
        subprocess.run([binary], env={"WASM_COUNTS": str(counts)}, stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        pass
    true = struct.unpack(f"<{counts.stat().st_size // 8}Q", counts.read_bytes())
    dice, fake = random.Random(binary.name), list(true[:1])
    while len(fake) < len(true):
        fake += [dice.choice((0, 0, 1000))] * min(dice.randrange(1, 40), len(true) - len(fake))
    counts.write_bytes(struct.pack(f"<{len(fake)}Q", *fake))
    # Clang への引数を見れば、機械語を混ぜたかどうかが分かる。
    trace = binary.with_name(binary.name + ".cc")
    clang = shlex.quote(os.environ.get("BLOOD_CC", "clang"))
    trace.write_text(f"""#!/bin/sh
case "$*" in *--section-start=.wasm_code*) : > {shlex.quote(str(trace))}.mixed;; esac
exec {clang} "$@"
""")
    trace.chmod(0o755)
    built = run([tool, "compile", source, binary, counts], env={**os.environ, **env, "BLOOD_CC": str(trace)})
    if built.returncode:
        return "compile: " + built.stderr.decode(errors="replace")[-300:]
    (mixed if pathlib.Path(f"{trace}.mixed").exists() else unmixed).append(binary.name)
    return None


mixed, unmixed = [], []


def suite(path):
    name = f"{path.parents[2].name}/{path.stem}"
    spec = {}
    if path.with_suffix(".json").exists():
        spec = json.loads(path.with_suffix(".json").read_text())
    binary = work / name.replace("/", "-")
    failure = compile(path, binary, BLOOD_WASM_OPT="1")
    if failure:
        return name, failure
    # 手順の列か、その 1 回分だけを書いた省略形。
    steps = spec.get("operations") or [
        {"type": "run", **{k: spec[k] for k in ("args", "env", "root") if k in spec}},
        *({"type": "read", "id": k, "payload": spec[k]} for k in ("stdout", "stderr") if k in spec),
        {"type": "wait", "exit_code": spec.get("exit_code", 0)},
    ]
    process = None
    try:
        for step in steps:
            match step["type"]:
                case "run":
                    env = step.get("env", {})
                    environment = {"WASM_ENV": ",".join(env), "WASM_DIRS": "", "WASM_ARG0": path.name, **env}
                    if step.get("root") or spec.get("root"):
                        # テストはファイルを書き換えるので、それぞれに写しを渡す。
                        root = work / (binary.name + ".dir")
                        shutil.copytree(path.parent / (step.get("root") or spec["root"]), root, symlinks=True)
                        environment["WASM_DIRS"] = f"{root}::/"
                    process = subprocess.Popen(
                        [binary, *step.get("args", [])], env=environment, bufsize=0,
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                case "write":
                    process.stdin.write(step["payload"].encode())
                case "read":
                    want = step.get("payload", "").encode()
                    got = read_exactly(getattr(process, step.get("id", "stdout")), len(want))
                    if got != want:
                        return name, f"{step.get('id', 'stdout')} {got!r}"
                case "wait":
                    _, errors = process.communicate(timeout=60)
                    if process.returncode != step.get("exit_code", 0):
                        return name, f"exit {process.returncode}: " + errors.decode(errors="replace")[-300:]
                    # Clang での作り直しに逃げても出力は合うので、別に調べる。
                    if args.run and b"using Clang: " in errors:
                        return name, errors.decode(errors="replace")[-300:]
                case kind:
                    return name, f"unknown operation {kind}"
    except subprocess.TimeoutExpired:
        return name, "timeout"
    finally:
        if process and process.poll() is None:
            process.kill()
            process.communicate()
    return name, None


def read_exactly(pipe, size):
    got = b""
    while len(got) < size and select.select([pipe], [], [], 30)[0]:
        more = pipe.read(size - len(got))
        if not more:
            break
        got += more
    return got


def preview2():
    source = pathlib.Path(__file__).with_name("wasip2.rs")
    for output, extra in (("native", []), ("p2.wasm", ["--target", "wasm32-wasip2"])):
        subprocess.run(["rustc", "--edition", "2021", "-O", *extra, source, "-o", work / output], check=True)
    failure = compile(work / "p2.wasm", work / "p2")
    if failure:
        return failure
    results = []
    for binary in ("native", "p2"):
        root = work / (binary + ".dir")
        root.mkdir()
        environment = {"GREETING": "やあ", "WASM_ENV": "GREETING", "WASM_DIRS": "."}
        done = run([work / binary, "one", "two words", "三"], cwd=root, env=environment, input=b"line\nsecond line\nlast")
        results.append((done.returncode, done.stdout.decode(), done.stderr.decode(), sorted(root.iterdir())))
    if results[0] == results[1]:
        return None
    lines = zip(results[0][1].splitlines(), results[1][1].splitlines())
    return "\n".join([f"native {a}\n    wasm   {b}" for a, b in lines if a != b] + [repr(r[0]) + " " + r[2] for r in results])


def preview3():
    """量の多い読み書き、途中で閉じる相手、流し続ける間のタイマー、多数の待ち。"""
    crate = pathlib.Path(__file__).with_name("wasip3")
    subprocess.run(["cargo", "build", "--quiet", "--release", "--target", "wasm32-wasip2", "--target-dir", work / "cargo"], cwd=crate, check=True)
    binary = work / "p3"
    failure = compile(work / "cargo/wasm32-wasip2/release/wasip3.wasm", binary)
    if failure:
        return failure
    root = work / "p3.dir"
    root.mkdir()
    data = os.urandom(20_000_003)
    (root / "a").write_bytes(data)
    environment = {"WASM_DIRS": f"{root}::/"}
    for mode in ("copy", "pass"):
        with open(root / "a", "rb") as file:
            for source, name in (({"stdin": file}, "ファイル"), ({"input": data}, "パイプ")):
                if run([binary, mode], env=environment, **source).stdout != data:
                    return f"{mode}: {name}から写した結果が違う"
        if run([binary, mode], env=environment, stdin=subprocess.DEVNULL).stdout:
            return f"{mode}: 空の入力"
    # 読み手が先に閉じたら、誤りとして伝わる。
    process = subprocess.Popen([binary, "pass"], env=environment, stdin=open(root / "a", "rb"), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    process.stdout.read(10)
    process.stdout.close()
    if b"Pipe" not in process.stderr.read() or process.wait(60) != 1:
        return "閉じたパイプへの書き込みが誤りにならない"
    with open("/dev/zero", "rb") as zero:
        done = subprocess.run([binary, "tick"], env=environment, stdin=zero, stdout=subprocess.DEVNULL, timeout=60)
    if done.returncode != 7:
        return "読み続ける間にタイマーが動かない"
    if run([binary, "file", "a", "b"], env=environment).returncode or (root / "b").read_bytes() != data:
        return "ファイルの写しが違う"
    if run([binary, "many", "10000"], env=environment).returncode:
        return "多数の待ち"
    return None


failed = 0
for label, target in (("preview1", "wasm32-wasip1"), ("WASI 0.3", "wasm32-wasip3")):
    files = sorted(p for p in SUITE.glob(f"*/testsuite/{target}/*.wasm") if args.only in p.stem)
    if not files:
        print(f"{label}: {SUITE} に該当するテストがないので省く")
        continue
    outside = [p for p in files if target == "wasm32-wasip3" and p.stem.startswith(("sockets-", "http-"))]
    files = [p for p in files if p not in outside]
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for name, problem in pool.map(suite, files):
            if problem:
                bad += 1
                print(f"{name}: {problem}")
    failed += bad
    print(f"{label}: {len(files) - bad} passed, {bad} failed" + (f"（未対応の sockets と http の {len(outside)} 本は対象外）" if outside else ""))
if not args.only:
    problem = preview2()
    failed += bool(problem)
    print("WASI 0.2: " + (problem or "ネイティブと一致"))
    problem = preview3()
    failed += bool(problem)
    print("WASI 0.3 の量と同時実行: " + (problem or "passed"))
if args.mixed:
    print(f"機械語を混ぜる関数がなかったもの: {len(unmixed)}")
    if not mixed:
        failed += 1
        print("どれにも機械語が混ざっていない。混ぜる条件を満たさない環境か、混ぜる処理の誤り")
sys.exit(bool(failed))
