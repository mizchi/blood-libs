#!/usr/bin/env python3
"""run と compile が、段を切り替えながら同じ結果を出すかを調べる。

コアとコンポーネントを 1 つずつ、初回用の版、裏で最適化した版、単体の実行ファイルで動かす。
初回の変換に対応した環境では、Clang での作り直しに逃げていないことも確かめる。
x86-64 では、初回の実行回数の記録が、最適化した版を作るのに使われることも確かめる。
記録が実際の動きと食い違い、よく動く関数が軽く最適化されても、結果が変わらないことも確かめる。
初回用の機械語を収めたファイルが壊れていれば、動かす前に断ることも確かめる。
キャッシュの入ったディレクトリを --dir で渡すと、動かす前に断ることも確かめる。
同じ入力を読み直さずに済ませる仕組みが、書き換えた入力を取り違えないことも確かめる。
裏の作業が途中で止まっても、次の回に、記録に合わせた版ができることも確かめる。
clang と wasm-tools を PATH に入れておく。
"""
import argparse, itertools, os, pathlib, platform, random, re, resource, shlex, shutil, signal, struct, subprocess, sys, tempfile, time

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
# 標準入力が閉じるまで読み続ける。
WAIT = """(module
  (import "wasi_snapshot_preview1" "fd_read" (func $read (param i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 1)
  (data (i32.const 0) "\\10\\00\\00\\00\\01\\00\\00\\00")
  (func (export "_start")
    (loop $more
      (drop (call $read (i32.const 0) (i32.const 0) (i32.const 1) (i32.const 8)))
      (br_if $more (i32.load (i32.const 8))))))
"""


def many_functions(count, large):
    """互いに呼び合う count 個の関数を持つモジュールと、それが書き出す文字列。large 番の関数はとても大きい。"""
    dice, mask = random.Random(8), 2**64 - 1
    steps = []
    for i in range(count):
        ops = [(dice.choice(("add", "xor", "mul", "rotl")), dice.getrandbits(62) | 1) for _ in range(900 if i in large else 12)]
        steps.append((ops, [j for j in (i + 1, i + 7) if j < count]))

    def run(i, x):
        ops, calls = steps[i]
        for name, k in ops:
            x = {"add": x + k, "xor": x ^ k, "mul": x * k, "rotl": x << k % 64 | x >> (64 - k % 64)}[name] & mask
            # 分岐を挟んで、数える場所を増やす。
            if name == "xor" and x & 1:
                x = x + i & mask
        for bit, j in enumerate(calls):
            if x >> bit & 1:
                x = run(j, x)
        return x

    text = []
    for i, (ops, calls) in enumerate(steps):
        body = []
        for name, k in ops:
            body.append(f"(local.set 0 (i64.{name} (local.get 0) (i64.const {k})))")
            if name == "xor":
                body.append(f"(if (i32.wrap_i64 (i64.and (local.get 0) (i64.const 1))) (then (local.set 0 (i64.add (local.get 0) (i64.const {i})))))")
        for bit, j in enumerate(calls):
            body.append(f"(if (i32.wrap_i64 (i64.and (i64.shr_u (local.get 0) (i64.const {bit})) (i64.const 1))) (then (local.set 0 (call $f{j} (local.get 0)))))")
        text.append(f"(func $f{i} (param i64) (result i64) {' '.join(body)} (local.get 0))")
    x = 1
    for _ in range(2000):
        x = run(0, x)
    start = CORE[CORE.index('  (func (export "_start")'):].replace("(call $factorial (i64.const 12))", "(i64.const 1)")
    start = start.replace("    (local.set $at (i32.const 25))", """    (local.set $at (i32.const 2000))
    (loop $again
      (local.set $n (call $f0 (local.get $n)))
      (br_if $again (local.tee $at (i32.sub (local.get $at) (i32.const 1)))))
    (local.set $at (i32.const 41))""")
    head = CORE[:CORE.index("  (table 1 funcref)")]
    data = '  (data (i32.const 0) "\\10\\00\\00\\00\\1a\\00\\00\\00")\n  (data (i32.const 16) "                         \\0a")\n'
    return head + data + "\n".join(text) + "\n" + start, f"{x:>25}\n"


parser = argparse.ArgumentParser()
parser.add_argument("--wasm", required=True, type=pathlib.Path, help="ビルド済みの blood_libs.wasm.main")
args = parser.parse_args()
tool = args.wasm.resolve()
arm = platform.machine() in ("aarch64", "arm64")
failed = 0

with tempfile.TemporaryDirectory() as scratch:
    work = pathlib.Path(scratch)
    cache = work / "cache"
    (work / "core.wat").write_text(CORE)

    # 記録を渡されたかどうかを残してから、本物の Clang に任せる。
    mark, compiler = work / "profiled", work / "cc"
    compiler.write_text(f"""#!/bin/sh
case "$*" in *-fprofile-sample-use=*) : > {shlex.quote(str(mark))};; esac
exec clang "$@"
""")
    compiler.chmod(0o755)

    def expect(label, good):
        global failed
        failed += not good
        print(f"{label}: " + ("passed" if good else "失敗"), flush=True)

    def small_files():
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (24, 24))

    def used_profile(label):
        global failed
        if platform.system() == "Linux" and not arm:
            failed += not mark.exists()
            print(f"{label}: " + ("passed" if mark.exists() else "記録が使われていない"), flush=True)
        mark.unlink(missing_ok=True)

    def check(label, command, want, tier="", **extra):
        global failed
        env = {**os.environ, "BLOOD_WASM_CACHE": str(cache), "BLOOD_WASM_TIER": tier, "BLOOD_CC": str(compiler), **extra}
        done = subprocess.run([str(c) for c in command], capture_output=True, text=True, errors="replace", timeout=300, env=env)
        good = (done.returncode, done.stdout, done.stderr.strip()) == (0, want, "")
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
            used_profile(f"{name} 初回の記録")
            check(f"{name} 最適化した版", [tool, "run", wasm], want)
            while (left := [p.name for p in cache.iterdir() if p.suffix in (".lock", ".counts")]) and time.monotonic() < limit:
                time.sleep(0.2)
            failed += bool(left)
            if left:
                print(f"{name} 後始末: {left} が残っている")
        else:
            failed += 1
            print(f"{name} 最適化した版: 120 秒待ってもできない")
        for tier, label in (("quick", "初回用の実行ファイル"), ("", "最適化した実行ファイル")):
            out = work / f"{name}{tier}"
            check(f"{name} {label}を作る", [tool, "compile", wasm, out], "", tier=tier)
            check(f"{name} {label}", [out], want)
            # 1 つで動く実行ファイルは、ほかのファイルを指す環境変数があっても、自分の中身を使う。
            check(f"{name} {label}に別のファイルを渡す", [out], want, WASM_BLOB=str(wasm))
        # 台だけでは動かない。機械語のファイルが途中で切れていれば、動かす前に断る。
        # 使う台の名前は、ファイルの 32 バイト目から入っている。
        whole = max(cache.glob("*.quick"), key=lambda p: p.stat().st_mtime_ns)
        kind = whole.read_bytes()[32:64].rstrip(b"\0").decode()
        base = next(p for p in cache.glob(f"base-{kind}-*") if len(p.name) == len(f"base-{kind}-") + 64)
        cut = work / "cut"
        for label, size in (("空の", 0), ("先頭だけの", 64), ("最後が欠けた", whole.stat().st_size - 1), ("元のままの", None)):
            cut.write_bytes(whole.read_bytes()[:size])
            done = subprocess.run([base], env={**os.environ, "WASM_BLOB": str(cut)}, capture_output=True, text=True)
            good = done.returncode == 0 if size is None else done.returncode > 0 and "program" in done.stderr and not done.stdout
            expect(f"{name} {label}機械語のファイル", good)
        done = subprocess.run([base], env={k: v for k, v in os.environ.items() if k != "WASM_BLOB"}, capture_output=True, text=True)
        expect(f"{name} 機械語のファイルを渡さない台", done.returncode > 0 and "no program" in done.stderr)
        if platform.system() == "Linux" and not arm:
            out, counts = work / f"{name}-count", work / f"{name}.counts"
            check(f"{name} 実行回数を数える実行ファイルを作る", [tool, "compile", wasm, out], "", tier="count")
            check(f"{name} 実行回数を数える実行ファイル", [out], want, WASM_COUNTS=str(counts))
            # 書き込みが途中で失敗したら、記録を空にする。
            short = work / f"{name}.short"
            done = subprocess.run([out], env={**os.environ, "WASM_COUNTS": str(short)}, capture_output=True, text=True, preexec_fn=small_files)
            expect(f"{name} 途中までしか書けない記録", (done.returncode, done.stdout, short.stat().st_size) == (0, want, 0))
            mark.unlink(missing_ok=True)
            check(f"{name} 記録に合わせた実行ファイルを作る", [tool, "compile", wasm, out, counts], "")
            used_profile(f"{name} 渡した記録")
            check(f"{name} 記録に合わせた実行ファイル", [out], want)
            # 名前だけのセクションが増えた入力。数える場所はすべて同じでも、別の入力の記録は使わない。
            other = work / f"{name}-other.wasm"
            other.write_bytes(wasm.read_bytes() + b"\0\2\1x")
            check(f"{name} 別の入力の記録を渡す", [tool, "compile", other, out, counts], "")
            expect(f"{name} 別の入力の記録は使わない", not mark.exists())

    # 記録は分け方と作り方を変えるだけで、結果は変えない。回数をでたらめに書き換えて、いろいろな分け方をさせる。
    # あまり動かない関数は、この CPU に合わせて作るなら初回用の機械語のまま混ぜ、そうでなければ軽く最適化する。
    if platform.system() == "Linux" and not arm:
        source, want = many_functions(40, (3, 20))
        (work / "many.wat").write_text(source)
        wasm, out, counts, log = work / "many.wasm", work / "many", work / "many.counts", work / "parts"
        subprocess.run(["wasm-tools", "parse", work / "many.wat", "-o", wasm], check=True)
        check("関数の多い入力", [tool, "run", wasm], want, tier="quick")
        check("関数の多い入力の回数を数える", [tool, "compile", wasm, out], "", tier="count")
        check("関数の多い入力の記録を取る", [out], want, WASM_COUNTS=str(counts))
        parts = work / "parts-cc"
        parts.write_text(f"""#!/bin/sh
case "$*" in *-fprofile-sample-use=*) echo full;; *-DLIGHT*) echo light;; *) echo other;; esac >> {shlex.quote(str(log))}
case "$*" in *--section-start=.wasm_code*) echo mixed;; esac >> {shlex.quote(str(log))}
exec clang "$@"
""")
        parts.chmod(0o755)
        true = struct.unpack(f"<{counts.stat().st_size // 8}Q", counts.read_bytes())
        flags = set(re.search(r"^flags\s*:(.*)", pathlib.Path("/proc/cpuinfo").read_text(), re.M)[1].split())
        ways = [("軽い最適化", "x86-64-v2", "light")]
        if {"avx2", "bmi2", "abm", "popcnt", "fma"} <= flags:
            ways.append(("機械語", "native", "mixed"))
        for (way, cpu, kind), (seed, share) in itertools.product(ways, enumerate((1, 0, 0.1, 0.3, 0.7))):
            dice, fake = random.Random(seed), list(true[:1])
            while len(fake) < len(true):
                length, scale = dice.randrange(1, 60), dice.choice((1, 50, 10**6)) if dice.random() < share else 0
                fake += [n * scale for n in true[len(fake):len(fake) + length]]
            counts.write_bytes(struct.pack(f"<{len(true)}Q", *(true if share == 1 else fake)))
            log.unlink(missing_ok=True)
            label = f"{way}と、" + ("本当の記録" if share == 1 else f"食い違う記録 {seed}")
            check(f"{label}で作る", [tool, "compile", wasm, out, counts], "", BLOOD_CC=str(parts), BLOOD_WASM_CPU=cpu)
            check(label, [out], want)
            kinds = set(log.read_text().split())
            expect(f"{label}で、しっかり最適化する分割とそうでない関数ができる", kind in kinds and (share == 0 or "full" in kinds))
            expect(f"{label}で、もう一方の作り方を使わない", not {"light", "mixed"} - {kind} & kinds)

    # 動いている間にも、記録は時計の合図で保存される。その後の書き直しが途中で失敗したら、前の記録と混ざらないように空にする。
    if platform.system() == "Linux" and not arm:
        (work / "wait.wat").write_text(WAIT)
        subprocess.run(["wasm-tools", "parse", work / "wait.wat", "-o", work / "wait.wasm"], check=True)
        out, counts = work / "wait", work / "wait.counts"
        check("待ち続ける実行ファイルを作る", [tool, "compile", work / "wait.wasm", out], "", tier="count")
        running = subprocess.Popen([out], stdin=subprocess.PIPE, env={**os.environ, "WASM_COUNTS": str(counts)},
                                   preexec_fn=lambda: signal.signal(signal.SIGXFSZ, signal.SIG_IGN))
        try:
            limit = time.monotonic() + 60
            while not (counts.exists() and counts.stat().st_size) and time.monotonic() < limit:
                time.sleep(0.01)
            saved = counts.exists() and counts.stat().st_size > 16
            resource.prlimit(running.pid, resource.RLIMIT_FSIZE, (16, 16))
            running.stdin.close()
            expect("動いている間の記録の保存", saved)
            expect("書き直しに失敗した記録", running.wait(timeout=60) == 0 and counts.stat().st_size == 0)
        finally:
            # 待ち時間を超えて失敗しても、残さない。
            running.kill()
            running.wait()

    # キャッシュの中の機械語をゲストが書き換えられると、囲いの外に出てしまう。入ったディレクトリは、どう書いても断る。
    wasm, want, side = work / "core.wasm", "479001600\n", work / "cache-side"
    side.mkdir()
    (side / "up").symlink_to(work)
    (side / "in").symlink_to(cache)
    fresh = work / "fresh"
    for label, dirs, place in (("そのもの", [cache], cache), ("ゲストでの名前を付けた", [f"{cache}::/data"], cache), ("上の", [work], cache),
                               ("相対パスの", ["."], cache), ("根の", ["/"], cache), ("末尾に / のある", [f"{work}/"], cache),
                               ("リンクの先の", [side / "in"], cache), ("リンクの先の上の", [f"{side / 'up'}::/"], cache),
                               ("2 つ目の", [side, work], cache), ("改行の後の", [f"{side}\n{work}"], cache),
                               ("置き場所がリンクのときの", [work], side / "in"), ("置き場所がまだないときの", [fresh], fresh / "a" / "b")):
        fresh.mkdir(exist_ok=True)
        for tier in ("quick", "best", ""):
            env = {**os.environ, "BLOOD_WASM_CACHE": str(place), "BLOOD_WASM_TIER": tier}
            done = subprocess.run([str(tool), "run", *(str(x) for d in dirs for x in ("--dir", d)), str(wasm)], cwd=work, env=env, capture_output=True, text=True)
            expect(f"キャッシュの入った、{label}ディレクトリ {tier}", (done.returncode, done.stdout) == (2, "") and "contains the cache" in done.stderr)
    # まだない置き場所やその上を渡しても断る。`run` が置き場所を作るので、起動するときには開けてしまう。
    new, to_new = work / "new", work / "to-new"
    to_new.symlink_to(new)
    for label, given, place in (("そのもの", new, new), ("上の", new, new / "a" / "b"), ("リンクの先の", to_new, new)):
        for tier in ("quick", "best", ""):
            shutil.rmtree(new, ignore_errors=True)
            env = {**os.environ, "BLOOD_WASM_CACHE": str(place), "BLOOD_WASM_TIER": tier}
            done = subprocess.run([str(tool), "run", "--dir", str(given), str(wasm)], cwd=work, env=env, capture_output=True, text=True)
            expect(f"まだないキャッシュの入った、{label}ディレクトリ {tier}", (done.returncode, done.stdout) == (2, "") and "contains the cache" in done.stderr)
    # 入っていなければ、名前が似ていても動く。
    check("キャッシュの隣のディレクトリ", [tool, "run", "--dir", side, "--dir", f"{side}::/data", wasm], want, tier="quick")
    done = subprocess.run([tool, "run", "--dir", work / "none", wasm], env={**os.environ, "BLOOD_WASM_CACHE": str(cache), "BLOOD_WASM_TIER": "quick"}, capture_output=True, text=True)
    expect("ないディレクトリ", done.returncode == 70 and "cannot open directory" in done.stderr)

    # 一度読んだ入力は、読み直さずにファイルの番号と変更時刻から引く。書き換えた入力を、前の中身と取り違えてはいけない。
    # 2 つのモジュールは同じ大きさで、答えだけが違う。
    texts = {"479001600\n": CORE, " 39916800\n": CORE.replace("i64.const 12", "i64.const 11")}
    files = {}
    for want, text in texts.items():
        source = work / "same.wat"
        source.write_text(text)
        files[want] = work / f"same{len(files)}.wasm"
        subprocess.run(["wasm-tools", "parse", source, "-o", files[want]], check=True)
    first, second = texts
    path, link, times = work / "changing.wasm", work / "link.wasm", os.stat(files[first])
    for want in (first, second, first):
        path.write_bytes(files[want].read_bytes())
        os.utime(path, ns=(times.st_atime_ns, times.st_mtime_ns))
        check("同じ場所の書き換えた入力", [tool, "run", path], want, tier="quick")
    for want in (first, second):
        link.unlink(missing_ok=True)
        link.symlink_to(files[want])
        check("別の入力を指し直したリンク", [tool, "run", link], want, tier="quick")
    # 書き換えてから 3 秒たつと、次に見つけた置き場所を信じる。信じていることは、置き場所を入れ替えて確かめる。
    time.sleep(3.1)
    places = {}
    for want in texts:
        before = set(cache.glob("at-*"))
        for p in before:
            p.unlink()
        check("落ち着いた入力", [tool, "run", files[want]], want, tier="quick")
        places[want] = [(p, os.readlink(p)) for p in cache.glob("at-*")]
    if [len(p) for p in places.values()] == [1, 1]:
        place = places[second][0][0]
        place.unlink()
        place.symlink_to(places[first][0][1])
        check("読み直さずに引いた入力", [tool, "run", files[second]], first, tier="quick")
    else:
        failed += 1
        print(f"入力の置き場所の控えがない: {places}")

    # 止まった作業が残した印は、次の回が片づける。その回は記録を取っていないので、最適化した版は、さらに次の回に作る。
    (work / "stopped.wat").write_text(CORE.replace("i64.const 12", "i64.const 10"))
    wasm, want = work / "stopped.wasm", "  3628800\n"
    subprocess.run(["wasm-tools", "parse", work / "stopped.wat", "-o", wasm], check=True)
    before = set(cache.glob("*.quick"))
    check("止まった作業の準備", [tool, "run", wasm], want, tier="quick")
    best = (set(cache.glob("*.quick")) - before).pop().with_suffix("")
    lock = best.with_suffix(".lock")
    lock.mkdir()
    gone = subprocess.Popen(["true"])
    gone.wait()
    (lock / "pid").write_text(f"{gone.pid}\n")

    def wait(done):
        limit = time.monotonic() + 120
        while not done() and time.monotonic() < limit:
            time.sleep(0.1)
        return done()

    check("止まった作業が残っている回", [tool, "run", wasm], want)
    expect("止まった作業の片づけ", wait(lambda: not lock.exists()) and not best.exists())
    check("書き換わった入力の記録", [tool, "prepare", wasm, cache / ("0" * 64 + ".counts")], "")
    expect("書き換わった入力の記録では作らない", not best.exists())
    mark.unlink(missing_ok=True)
    check("片づけた次の回", [tool, "run", wasm], want)
    expect("片づけた次の回の最適化", wait(best.exists))
    used_profile("片づけた次の回の記録")
    wait(lambda: not lock.exists())
sys.exit(bool(failed))
