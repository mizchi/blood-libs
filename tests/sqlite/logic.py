#!/usr/bin/env python3
"""公式の sqllogictest 全 622 ファイルを Blood 版に流す。

    python3 tests/sqlite/logic.py [--bin 実行ファイル] [--jobs 4] [-k ファイル名の一部]

初回は GitHub から約 116 MB を取得し、dist/sqllogictest に展開する (約 1.2 GB)。
判定は cli/sqlite_logic.blood がファイルごとにプロセス内で行う。
"""
import argparse
import os
import re
import subprocess
import sys
import tarfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMIT = "c93ac416f05635ff5cc490009add936d9753d01d"
FOLDER = ROOT / "dist" / "sqllogictest"
FILES = 622
RECORDS = 5_939_879  # 本家 3.55.0 を組み込んだ公式ランナーが数えた件数
LINE = re.compile(r": (\d+) 件、相違 (\d+)、対象外 (\d+) \((\d+) ms\)$")


def fetch():
    tests = FOLDER / f"sqllogictest-{COMMIT}" / "test"
    if not (FOLDER / COMMIT).exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        url = f"https://codeload.github.com/gregrahn/sqllogictest/tar.gz/{COMMIT}"
        print(f"取得中: {url}", flush=True)
        with urllib.request.urlopen(url) as r, tarfile.open(fileobj=r, mode="r|gz") as t:
            t.extractall(FOLDER, filter="data")
        (FOLDER / COMMIT).touch()
    return tests


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bin", help="作成済みの実行ファイル")
    ap.add_argument("--batch", help="一括実行を試みる行数の下限 (0 なら必ず試みる)")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("-k", default="", help="ファイル名の一部で絞る")
    args = ap.parse_args()
    tests = fetch()
    binary = str(Path(args.bin).resolve() if args.bin else ROOT / "dist" / "sqlite-logic")
    if not args.bin:
        env = dict(os.environ, PATH=f"{Path.home()}/.blood/bin:{os.environ['PATH']}")
        subprocess.run(["blood", "build", "--release", "playground.sqlite.logic.main", "-o", binary], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
    files = sorted((p for p in tests.rglob("*.test") if args.k in str(p.relative_to(tests))), key=lambda p: -p.stat().st_size)
    began = time.monotonic()
    records = errors = skipped = 0

    def run(path):
        return subprocess.run([binary, *(["--batch", args.batch] if args.batch else []), str(path.relative_to(tests))], cwd=tests, capture_output=True, text=True)

    with ThreadPoolExecutor(args.jobs) as pool:
        for path, done in zip(files, pool.map(run, files)):
            m = LINE.search(done.stdout.strip())
            if not m or (done.returncode != 0) != (m[2] != "0"):
                errors += 1
                print(f"{path.relative_to(tests)}: 異常終了 {done.returncode} {done.stderr[:300]}")
                continue
            records += int(m[1])
            errors += int(m[2])
            skipped += int(m[3])
            if m[2] != "0":
                print(done.stdout.strip())
    print(f"{len(files)} ファイル、{records} 件、相違 {errors}、他の DB 用で対象外 {skipped} ({time.monotonic() - began:.1f} 秒)")
    if not args.k and (len(files), records) != (FILES, RECORDS):
        print(f"件数が違います。本家では {FILES} ファイル、{RECORDS} 件です")
        return 1
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
