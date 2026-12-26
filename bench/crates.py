"""pkgs/ にある crate の移植と元の crate に同じ入力を与え、出力が同じことを確かめながら速さを比べる。

    python3 bench/crates.py               全部
    python3 bench/crates.py heck css      選んだパッケージだけ
    python3 bench/crates.py css.parse     場面を 1 つだけ
    python3 bench/crates.py --quick css   直しながら測る。つなぎ直しが速い代わりに、crate は遅くなる (場面によっては 5 倍)。比べるときは使わない
    python3 bench/crates.py --check 500   測る代わりに、データ構造の移植を乱数の入力 500 個ずつで照合する
    python3 bench/crates.py --write       全部を測り、bench/CRATES.md と CRATES.md、pkgs/README.md、各パッケージの README を書き直す
    python3 bench/crates.py --index       測らずに、bench/CRATES.md と CRATES.md にある値から pkgs/README.md の表を作り直す

出力が 1 つでも違えば失敗する。計測した値は dist/crates/bench.json に残す。
"""
import argparse
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRATES = ROOT / "tests/crates"
WORK = ROOT / "dist/crates"
REPORT = ROOT / "dist/crates/bench.json"
TABLE = Path(__file__).with_name("CRATES.md")
START, END = "<!-- results -->", "<!-- /results -->"
LIST = ROOT / "CRATES.md"
INDEX = ROOT / "pkgs/README.md"
SPEED, SPEED_END = "<!-- speed -->", "<!-- /speed -->"


def build(profile):
    """移植を静的ライブラリにし、元の crate と同じプログラムにつなぐ。"""
    work = WORK / profile
    work.mkdir(parents=True, exist_ok=True)
    library = work / "libports.a"
    subprocess.run(["blood", "build", "oracle.bench.ports_bench", "--release", "--opt", "3",
                    "--emit", "staticlib", "-o", library], cwd=ROOT, check=True)
    # Blood の --release と同じ命令を crate にも使わせる。
    flags = "-C target-cpu=x86-64-v3" if platform.machine() in ("x86_64", "AMD64") else ""
    # cargo はライブラリの変化に気づかない。main.rs が読む環境変数で、中身が変わったことを伝える。
    ports = hashlib.sha256(library.read_bytes()).hexdigest()
    subprocess.run(["cargo", "rustc", "--quiet", "--locked", "--features", "bench", "--bin", "bench",
                    "--profile", profile, "--target-dir", work, "--", "-L", f"native={work}"],
                   cwd=CRATES, env={**os.environ, "RUSTFLAGS": flags, "PORTS": ports}, check=True)
    return work / profile / "bench"


def time(ns):
    """3 桁に丸めた時間。"""
    for unit, size in (("ns", 1), ("µs", 1e3), ("ms", 1e6)):
        value = ns / size
        if value < 1000 or unit == "ms":
            return f"{value:,.{max(0, 3 - len(str(int(value))))}f} {unit}"


def ratio(x):
    return f"{x:.4f}" if x < 0.01 else f"{x:.2f}"


def summary(names, ratios):
    """場面の数と、速い・同じくらい・遅いの内訳。ratios は表に載せる桁に丸めた値。"""
    faster, slower, far = sum(r > 1.1 for r in ratios), sum(map(is_slower, ratios)), sum(r < 0.2 for r in ratios)
    return (f"{len(ratios)} scenes from {len(set(names))} packages. The port is more than 1.1 times as fast in {faster}, about the same in "
            f"{len(ratios) - faster - slower}, and slower in {slower}, of which {far} are more than 5 times slower. "
            f"The median ratio is {statistics.median(ratios):.2f}.")


def is_slower(r):
    return r < 0.91


def medians(row):
    return [row[side]["statistics"]["median_ns"] for side in ("rust", "blood")]


def measure(exe, samples, names):
    run = subprocess.run([exe, str(samples), *names], stdout=subprocess.PIPE, text=True)
    if run.returncode:
        sys.exit(f"計測のプログラムが途中で終わった: {run.returncode}")
    return [json.loads(line) for line in run.stdout.splitlines()]


def check(exe, count, names):
    """場面ごとに count 個の乱数の入力で照合する。食い違いは、縮めた入力といっしょに見せる。"""
    run = subprocess.run([exe, "check", str(count), *names], stdout=subprocess.PIPE, text=True)
    if run.returncode:
        sys.exit(f"照合のプログラムが途中で終わった: {run.returncode}\n{run.stdout[-2000:]}")
    rows = [json.loads(line) for line in run.stdout.splitlines()]
    for row in rows:
        if row["status"] == "matched":
            print(f"{row['name']:28}{row['cases']:>6} 個一致 {row['bytes']:>12,} バイト")
        else:
            print(f"{row['name']}: {row['cases']} 個中 {row['wrong']} 個で出力が違う\n  入力       {row['input']}\n"
                  f"  元の crate {row['rust']!r}\n  移植       {row['blood']!r}")
    if not rows:
        sys.exit("その名前の照合はない")
    if any(row["status"] != "matched" for row in rows):
        sys.exit(1)


def quietest(rounds):
    """ほかの処理の負荷は数秒続くことがある。場面ごとに、両方の時間の和が最も短い周を採る。"""
    return [min(same, key=lambda row: sum(medians(row))) for same in zip(*rounds)]


def show(row):
    if row["status"] == "matched":
        rust, blood = medians(row)
        print(f"{row['name']:28}{time(rust):>12}{time(blood):>12}{ratio(row['speedup']):>12}")
    else:
        print(f"{row['name']}: 出力が違う\n  元の crate {row['rust']!r}\n  移植       {row['blood']!r}")


def originals():
    """Cargo.toml での名前から、crate の本当の名前と版を引く。"""
    data = json.loads(subprocess.check_output(["cargo", "metadata", "--locked", "--format-version", "1"], cwd=CRATES))
    packages = {package["id"]: package for package in data["packages"]}
    root = next(node for node in data["resolve"]["nodes"] if node["id"] == data["resolve"]["root"])
    # ライブラリの名前がパッケージの名前と違うもの (Inflector) は、どちらでも引けるようにする。
    found = [(dep["name"], packages[dep["pkg"]]) for dep in root["deps"]]
    found = [(package["name"].replace("-", "_"), package) for _, package in found] + found
    return {name: f"`{package['name']}` {package['version']}" for name, package in found}


def table(rows):
    crates = originals()
    lines = [summary([row["name"].split(".")[0] for row in rows], [float(ratio(row["speedup"])) for row in rows]),
             "", "| Package and scene | What is measured | Original | Its time | Port | Ratio |", "| --- | --- | --- | ---: | ---: | ---: |"]
    for row in sorted(rows, key=lambda r: r["name"]):
        package, scene = row["name"].split(".")
        rust, blood = medians(row)
        lines.append(f"| [`{package}`](../pkgs/{package}) `{scene}` | {row['what']} | {crates[row['crate'].replace('-', '_')]} "
                     f"| {time(rust)} | {time(blood)} | {ratio(row['speedup'])} |")
    return "\n".join(lines)


def section(rows, crates):
    """README に入れる、そのパッケージの速さ。"""
    lines = [SPEED, "## Speed", "", "How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. "
             "Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).",
             "", "| | What is measured | Crate | Speed |", "| --- | --- | --- | ---: |"]
    lines += [f"| `{row['name'].split('.')[1]}` | {row['what']} | {crates[row['crate'].replace('-', '_')]} | {ratio(row['speedup'])} |"
              for row in sorted(rows, key=lambda r: r["name"])]
    return "\n".join([*lines, SPEED_END, ""])


def placed(text, new):
    """前の節と置き換える。まだなければ、crate との違いかライセンスの前に入れる。"""
    if SPEED in text:
        head, rest = text.split(SPEED)
        return head + new + rest.split(SPEED_END + "\n")[1]
    at = re.search(r"^## (Differences|Licence)", text, re.M).start()
    return f"{text[:at]}{new}\n{text[at:]}"


def listed(text, packages):
    """CRATES.md の一覧の列 Speed に、パッケージの場面の比の中央値を入れる。"""
    def row(match):
        rows = packages.get(match[2], [])
        speed = ratio(statistics.median(r["speedup"] for r in rows)) if rows else "–"
        return f"{match[1]} {speed} |"
    return re.sub(r"^(\| \d+\+? \| \[[^]]*\]\(pkgs/(\w+)\) \| `\w+` \|) [\d.–]+ \|", row, text, flags=re.M)


def between(path, new):
    head, rest = path.read_text().split(START)
    path.write_text(f"{head}{START}\n{new}\n{END}{rest.split(END)[1]}")


def index():
    """pkgs/README.md の表。どのパッケージがどの crate の何倍の速さかを、1 か所で見られるようにする。"""
    scenes = re.findall(r"^\| \[`(\w+)`\]\S+ `(\w+)` \| (.*) \| (`[^`]+` \S+) \| [^|]+ \| [^|]+ \| ([\d.]+) \|$", TABLE.read_text(), re.M)
    packages, about = {}, {}
    for name, *scene in scenes:
        packages.setdefault(name, []).append(scene)
    # 1 つのパッケージが、説明の違う crate をいくつか兼ねることがある。
    for name, speed, does in re.findall(r"^\| \d+\+? \| \[[^]]*\]\(pkgs/(\w+)\) \| `\w+` \| ([\d.–]+) \| (.*) \|$", LIST.read_text(), re.M):
        found = about.setdefault(name, (speed, []))[1]
        if does not in found:
            found.append(does)
    lines = [summary([s[0] for s in scenes], [float(s[4]) for s in scenes]), "", "### Slower than the crate", "",
             "The scenes in which the port takes more than 1.1 times as long, the slowest first.", "",
             "| Package and scene | What is measured | Crate | Speed |", "| --- | --- | --- | ---: |"]
    for name, scene, what, crate, r in sorted((s for s in scenes if is_slower(float(s[4]))), key=lambda s: float(s[4])):
        lines.append(f"| [`{name}`]({name}#speed) `{scene}` | {what} | {crate} | {r} |")
    lines += ["", "### All ports", "", "| Package | Crate | Speed | Each scene | What it does |", "| --- | --- | ---: | --- | --- |"]
    for name, (speed, does) in sorted(about.items()):
        own = packages.get(name, [])
        crates = ", ".join(dict.fromkeys(crate for _, _, crate, _ in own))
        each = ", ".join(f"`{scene}` {r}" for scene, _, _, r in own)
        lines.append(f"| [`{name}`]({name}#speed) | {crates} | {speed} | {each} | {'. '.join(does)} |")
    return "\n".join(lines)


def write(rows):
    between(TABLE, table(rows))
    crates = originals()
    packages = {}
    for row in rows:
        packages.setdefault(row["name"].split(".")[0], []).append(row)
    for name, own in packages.items():
        readme = ROOT / "pkgs" / name / "README.md"
        readme.write_text(placed(readme.read_text(), section(own, crates)))
    LIST.write_text(listed(LIST.read_text(), packages))
    between(INDEX, index())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help="パッケージか場面の名前")
    parser.add_argument("--samples", type=int, default=10, help="1 周での計測の回数 (既定は 10)")
    parser.add_argument("--rounds", type=int, default=3, help="全体を測る周の数 (既定は 3)")
    parser.add_argument("--quick", action="store_true", help="つなぎ直しの速いビルドで測る")
    parser.add_argument("--check", type=int, metavar="N", help="測る代わりに、場面ごとに N 個の乱数の入力で照合する")
    parser.add_argument("--write", action="store_true", help="bench/CRATES.md と CRATES.md、pkgs/README.md、各パッケージの README を書き直す")
    parser.add_argument("--index", action="store_true", help="測らずに、今ある値から pkgs/README.md の表を作り直す")
    args = parser.parse_args()
    if args.write and (args.names or args.quick):
        parser.error("--write は全部を、ふつうのビルドで測るときだけ使える")
    if args.index:
        return between(INDEX, index())
    exe = build("quick" if args.quick or args.check else "speed")
    if args.check:
        return check(exe, args.check, args.names)
    rounds = [measure(exe, args.samples, args.names)]
    if not rounds[0]:
        parser.error("その名前の場面はない")
    if all(row["status"] == "matched" for row in rounds[0]):
        rounds += [measure(exe, args.samples, args.names) for _ in range(args.rounds - 1)]
    wrong = [row for rows in rounds for row in rows if row["status"] != "matched"]
    rows = wrong or quietest(rounds)
    print(f"{'':28}{'crate':>12}{'Blood':>12}{'crate/Blood':>12}")
    for row in rows:
        show(row)
    REPORT.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    if wrong:
        sys.exit(f"{len({row['name'] for row in wrong})} 件で出力が違う")
    print(f"{len(rows)} 件すべてで出力が一致")
    if args.write:
        write(rows)


if __name__ == "__main__":
    main()
