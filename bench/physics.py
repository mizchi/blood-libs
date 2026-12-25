"""物理エンジン 4 種を計測し、指定した既存エンジンと同じ場面で比べる。"""
import argparse
import fcntl
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "bench/physics"
OUT = ROOT / "dist/physics"
SUITES = ("rigid2", "rigid3", "sand", "voxel")
# 100 段のピラミッドは matter.js だと数十 step で崩れ始めるので、JavaScript 側は最初の 30 step で比べる。
JS = {"rigid2": ("matter", "planck", "rapier2d"), "rigid3": ("cannon", "rapier3d")}


def run(cmd, **kw):
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def rows(engine, cmd, **kw):
    text = subprocess.run([str(c) for c in cmd], check=True, stdout=subprocess.PIPE, text=True, **kw).stdout
    return [{"engine": engine, **json.loads(line)} for line in text.splitlines()]


def build_c(name, src):
    """Box2D / Box3D を公式の Release 設定でビルドし、計測用の main とつなぐ。"""
    cc = os.environ.get("CC") or shutil.which("clang") or "cc"
    out = OUT / name
    upper = name.upper()
    options = [f"-D{upper}_{o}=OFF" for o in ("SAMPLES", "BENCHMARKS", "UNIT_TESTS", "VALIDATE")]
    run(["cmake", "-S", src, "-B", out, "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_C_COMPILER={cc}", *options], stdout=subprocess.DEVNULL)
    run(["cmake", "--build", out, "--target", name, "--parallel"], stdout=subprocess.DEVNULL)
    exe = OUT / f"{name}-bench"
    lib = next(out.rglob(f"lib{name}.a"))
    run([cc, "-O3", "-o", exe, HARNESS / f"{name}.c", f"-I{Path(src) / 'include'}", lib, "-lm", "-lpthread"])
    return exe


def build_rust(name, manifest):
    """AVX2 と FMA を使わせ、Blood 版と命令セットをそろえる。"""
    env = dict(os.environ)
    if os.uname().machine == "x86_64":
        env.setdefault("RUSTFLAGS", "-C target-cpu=x86-64-v3")
    run(["cargo", "build", "--release", "--quiet", "--manifest-path", manifest, "--target-dir", OUT / name], env=env)
    return OUT / name / "release"


def sandengine(src):
    crate = OUT / "sandengine-src"
    crate.mkdir(parents=True, exist_ok=True)
    sim = (Path(src) / "src/sim/mod.rs").resolve(strict=True)
    (crate / "main.rs").write_text((HARNESS / "sandengine.rs").read_text().replace("SANDENGINE_SIM", str(sim)).replace("clock.rs", str(HARNESS / "clock.rs")))
    (crate / "Cargo.toml").write_text(
        '[package]\nname = "sandengine-bench"\nversion = "0.0.0"\nedition = "2024"\n\n[[bin]]\nname = "sandengine-bench"\npath = "main.rs"\n\n'
        '[dependencies]\nrand = "0.10.1"\nglam = "0.32.1"\nbytemuck = { version = "1.25.0", features = ["derive"] }\n\n'
        '[profile.release]\nopt-level = 3\nlto = "fat"\ncodegen-units = 1\npanic = "abort"\n\n[workspace]\n')
    return build_rust("sandengine", crate / "Cargo.toml") / "sandengine-bench"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("suites", nargs="*", help=f"計測する種類 ({', '.join(SUITES)})。省略時は全部")
    p.add_argument("--box2d", metavar="DIR", help="erincatto/box2d のチェックアウト")
    p.add_argument("--box3d", metavar="DIR", help="erincatto/box3d のチェックアウト")
    p.add_argument("--sandengine", metavar="DIR", help="Ijtihed/sandengine のチェックアウト")
    p.add_argument("--pixel-lab", metavar="DIR", help="mizchi/pixel-lab のチェックアウト (Node.js 24 が必要)")
    p.add_argument("--rapier", action="store_true", help="Rust 版 Rapier (cargo が必要)")
    p.add_argument("--js", action="store_true", help="JavaScript と wasm のエンジン (Node.js と npm が必要)")
    p.add_argument("--label", action="store_true", help="cc3d と SciPy の連結成分ラベリング (Python に両方が必要)")
    p.add_argument("--rounds", type=int, default=1, help="全体を何周するか。場面ごとに平均が最も短い周を採る")
    p.add_argument("--threads", type=int, default=1, help="Blood・Box2D・Box3D のスレッド数。Blood で並列化しているのは剛体・砂・ボクセル。ほかのエンジンは常に 1 本")
    a = p.parse_args()
    suites = a.suites or SUITES
    if set(suites) - set(SUITES):
        p.error(f"種類は {', '.join(SUITES)} から選ぶ")
    if a.rounds < 1 or a.threads < 1:
        p.error("--rounds と --threads は 1 以上")
    OUT.mkdir(parents=True, exist_ok=True)
    # 同時に走らせると、ビルド結果を上書きし合い、時間も正しく測れない。
    lock = open(OUT / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        p.error("別の計測が実行中")
    node = os.environ.get("NODE", "node")

    # ビルドをすべて終えてから計測する。
    exe = OUT / "blood"
    run(["blood", "build", "playground.physbench.main", "--release", "--opt", "3", "-o", exe], cwd=ROOT)
    jobs = [("Blood", [exe, s]) for s in suites]
    for name, src, suite in [("box2d", a.box2d, "rigid2"), ("box3d", a.box3d, "rigid3")]:
        if src and suite in suites:
            bench = build_c(name, src)
            jobs += [(name, [bench, *scene, 600, a.threads, *rest]) for rest in ([], ["rest"]) for scene in [("pyramid", 40), ("pyramid", 100), ("pile", 5000)]]
    if a.rapier and set(suites) & {"rigid2", "rigid3", "voxel"}:
        bins = build_rust("rapier", HARNESS / "Cargo.toml")
        for suite, name, scenes in [
            ("rigid2", "rapier2", [("pyramid", 40), ("pyramid", 100), ("pile", 5000)]),
            ("rigid3", "rapier3", [("pyramid", 40), ("pyramid", 100), ("pile", 5000)]),
            ("voxel", "rapier3", [("rubble", 200)]),
        ]:
            if suite in suites:
                jobs += [("rapier", [bins / name, *scene, 600]) for scene in scenes]
    if a.js and set(suites) & set(JS):
        web = OUT / "js"
        web.mkdir(exist_ok=True)
        for f in ("js.mjs", "package.json"):
            shutil.copyfile(HARNESS / f, web / f)
        run(["npm", "install", "--silent", "--ignore-scripts", "--prefix", web])
        for suite in set(suites) & set(JS):
            jobs += [(e, [node, web / "js.mjs", e, 100, 30]) for e in JS[suite]]
    if a.sandengine and "sand" in suites:
        jobs.append(("sandengine", [sandengine(a.sandengine)]))
    if a.pixel_lab and "sand" in suites:
        jobs.append(("pixel-lab", [node, HARNESS / "pixellab.mjs", a.pixel_lab]))
    if a.label and "voxel" in suites:
        jobs.append(("label", [os.environ.get("PYTHON", "python3"), HARNESS / "label.py"]))

    env = dict(os.environ, BLOOD_THREADS=str(a.threads))
    best = {}
    for i in range(a.rounds):
        print(f"{i + 1} / {a.rounds} 周目", flush=True)
        for engine, cmd in jobs:
            for r in rows(engine, cmd, env=env):
                key = r["name"], r["engine"], r["steps"]
                if key not in best or r["mean_ns"] < best[key]["mean_ns"]:
                    best[key] = r
    out = list(best.values())
    # 途中で止まっても、前の結果が壊れないようにする。
    report = OUT / "physics-bench.json.tmp"
    report.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    report.replace(ROOT / "dist/physics-bench.json")

    ours = {r["name"]: r for r in out if r["engine"] == "Blood"}
    print(f"\n{'場面':<24}{'エンジン':<14}{'平均 ms':>10}{'中央値 ms':>10}{'Blood 比':>10}{'高さ m':>10}")
    for r in sorted(out, key=lambda r: (r["name"], r["engine"] != "Blood", r["mean_ns"])):
        base = ours.get(r["name"])
        # step 数の違う JavaScript と、1 回ごとの時間を比べる split は中央値、ほかは平均で比べる。
        key = "median_ns" if base and (base["steps"] != r["steps"] or r["name"] == "voxel.split") else "mean_ns"
        ratio = f"{r[key] / base[key]:.1f}" if base else "-"
        print(f"{r['name']:<24}{r['engine']:<14}{r['mean_ns'] / 1e6:>10.4f}{r['median_ns'] / 1e6:>10.4f}{ratio:>10}{r.get('last_y', 0):>10.2f}")


if __name__ == "__main__":
    main()
