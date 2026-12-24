#!/usr/bin/env python3
"""Blood 版 SQLite と本家 (Python の sqlite3) で同じ SQL の実行時間を測る。

    python3 bench/sqlite.py [--rows 100000] [--runs 5] [--bin 実行ファイル]

どちらもメモリ上のデータベースを使い、結果が一致することを確かめてから中央値を出す。
Blood 版は JSON の 1 行で要求と結果をやり取りするので、結果は数行に集約している。
"""
import argparse
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests" / "sqlite"))
from check import Blood, Native, build, difference, show

CREATE = [
    "CREATE TABLE t(id INTEGER PRIMARY KEY, k INT, v REAL, s TEXT)",
    "CREATE TABLE u(k INTEGER PRIMARY KEY, name TEXT)",
]


def work(rows):
    n = f"WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<{rows})"
    return [
        ("行の挿入", f"{n} INSERT INTO t SELECT i, i*7919%1000, i*0.5, 'row'||i FROM n"),
        ("小さい表の挿入", "INSERT INTO u SELECT DISTINCT k, 'name'||k FROM t"),
        ("索引の作成", "CREATE INDEX tk ON t(k)"),
        ("全件の集計", "SELECT count(*), sum(v), max(s) FROM t WHERE v > 10"),
        ("GROUP BY", "SELECT count(*), sum(c) FROM (SELECT k, count(*) c, avg(v) a FROM t GROUP BY k)"),
        ("主キーの参照", "SELECT sum(v) FROM t WHERE id IN (SELECT i*7%" + str(rows) + " FROM (SELECT id i FROM t WHERE id<=10000))"),
        ("索引で結合", "SELECT count(*), max(t.s) FROM u JOIN t ON t.k=u.k WHERE u.name LIKE 'name1%'"),
        ("並べ替え", "SELECT s FROM t ORDER BY v*-1, s LIMIT 5"),
        ("更新", "UPDATE t SET v=v+1 WHERE k<100"),
        ("削除", "DELETE FROM t WHERE k>=900"),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=int, default=100_000)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--bin")
    args = ap.parse_args()
    native, blood = Native(), Blood(args.bin or build())
    times = {}
    for _ in range(args.runs):
        native.new()
        blood.new()
        for sql in CREATE:
            native.run(sql, []), blood.run(sql, [])
        for name, sql in work(args.rows):
            t0 = time.perf_counter()
            a = native.run(sql, [])
            t1 = time.perf_counter()
            b = blood.run(sql, [])
            t2 = time.perf_counter()
            if difference(a, b):
                raise SystemExit(f"{name}: 結果が違います\n本家: {show(a)}\nBlood: {show(b)}")
            times.setdefault(name, []).append((t1 - t0, t2 - t1))
    print(f"{args.rows} 行、{args.runs} 回の中央値\n")
    print("| 処理 | 本家 (ms) | Blood (ms) | 倍率 |\n|---|---:|---:|---:|")
    for name, pairs in times.items():
        a, b = (statistics.median(x) * 1000 for x in zip(*pairs))
        print(f"| {name} | {a:.1f} | {b:.1f} | {b / a:.1f} |")


if __name__ == "__main__":
    main()
