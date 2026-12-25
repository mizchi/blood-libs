#!/usr/bin/env python3
"""Blood 版 SQLite と本家 (Python の sqlite3) で同じ SQL の実行時間を測る。

    python3 bench/sqlite.py [--rows 100000] [--runs 21] [--batch N|off] [--bin 実行ファイル]
    python3 bench/sqlite.py --mix      一括実行が効きにくいものも含む、ほかの使い方
    python3 bench/sqlite.py --file     ディスク上のファイル

項目ごとに本家と Blood 版を交互に走らせ、結果が一致することを確かめてから中央値を出す。
時間はどちらもプロセスの中で測り、構文解析から結果の行を得るまでを含む。Blood 版と
JSON の 1 行で要求と結果をやり取りする時間は「往復込み」にだけ入れる。
"""
import argparse
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests" / "sqlite"))
from check import Blood, Native, build, cell_of, difference, show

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


def mix(rows):
    """ほかの使い方。用意した表に、それぞれの文の並びを流す。"""
    setup = CREATE[:1] + [
        work(rows)[0][1],
        "CREATE INDEX tk ON t(k)",
        "CREATE TABLE m(id INTEGER PRIMARY KEY, a, b)",
        "INSERT INTO m SELECT id, CASE WHEN id%2 THEN id ELSE 'x'||id END, v FROM t",
        "BEGIN",
        "COMMIT",
    ]
    insert = [f"INSERT INTO t(k,v,s) VALUES({i},{i}.5,'n{i}')" for i in range(1000)]
    at = [i * 97 % rows + 1 for i in range(1000)]
    update = "UPDATE t SET v=v+1 WHERE k<100"
    return setup, [
        ("10 万行をそのまま返す", ["SELECT id, k, v, s FROM t"]),
        ("LIKE の部分一致 5 回", ["SELECT count(*) FROM t WHERE s LIKE '%99%'"] * 5),
        ("1 行の INSERT と全件の集計を交互に 10 回", [q for i in insert[:10] for q in (i, "SELECT count(*), sum(v) FROM t WHERE v>3")]),
        ("主キーで 1 行 SELECT、1000 回", [f"SELECT * FROM t WHERE id={i}" for i in at]),
        ("索引で 100 行の合計、200 回", [f"SELECT sum(v) FROM t WHERE k={i}" for i in range(200)]),
        ("1 行ずつ INSERT、1000 回", insert),
        ("主キーで 1 行 UPDATE、1000 回", [f"UPDATE t SET v=v+1 WHERE id={i}" for i in at]),
        ("BEGIN の中で INSERT、1000 回", ["BEGIN", *insert, "COMMIT"]),
        ("全件を調べて 1 行 UPDATE、10 回", [f"UPDATE t SET k=k+1 WHERE s='row{i * 991 + 5}'" for i in range(10)]),
        ("1 割の UPDATE と 1 行の INSERT を交互に 5 回", [q for i in insert[:5] for q in (update, i)]),
        ("型の混じる列の集計 10 回", ["SELECT count(*), sum(b) FROM m WHERE a > 100"] * 10),
        ("相関のある副問い合わせ", ["SELECT count(*) FROM t a WHERE v > (SELECT avg(v) FROM t b WHERE b.k=a.k AND b.id<200)"]),
        ("ウィンドウ関数", ["SELECT max(r) FROM (SELECT row_number() OVER (PARTITION BY k ORDER BY v) r FROM t)"]),
        ("UNION で重複を除く", ["SELECT count(*) FROM (SELECT k FROM t UNION SELECT id FROM t)"]),
    ]


def compare(native, blood, name, sql):
    t0 = time.perf_counter()
    rows = native.db.execute(sql).fetchall()
    t1 = time.perf_counter()
    b = blood.run(sql, [])
    t2 = time.perf_counter()
    rows = [[cell_of(v) for v in row] for row in rows]
    if b.get("rows") != rows:
        raise SystemExit(f"{name}: 結果が違います\n{sql}\n本家: {str(rows)[:300]}\nBlood: {b.get('error') or str(b['rows'])[:300]}")
    return (t1 - t0) * 1e3, b["ns"] / 1e6, (t2 - t1) * 1e3


def fresh(native, blood, where, n):
    """新しいデータベース。where があればその下のファイルを使う。"""
    native.new()
    if not where:
        return blood.new()
    native.db = sqlite3.connect(f"{where}/native{n}.db", isolation_level=None, cached_statements=0)
    native.db.text_factory = Native().db.text_factory
    blood.ask({"new": True, "path": f"{where}/blood{n}.db"})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=int, default=100_000)
    ap.add_argument("--runs", type=int)
    ap.add_argument("--bin")
    ap.add_argument("--batch")
    ap.add_argument("--mix", action="store_true")
    ap.add_argument("--file", action="store_true")
    args = ap.parse_args()
    runs = args.runs or (5 if args.mix else 21)
    Blood.batch = args.batch
    native, blood = Native(), Blood(args.bin or build())
    times = {}
    if args.mix:
        setup, cases = mix(args.rows)
    else:
        setup, cases = CREATE, [(name, [sql]) for name, sql in work(args.rows)]
    with tempfile.TemporaryDirectory() as where:
        n = 0
        for _ in range(runs):
            for i, (name, sqls) in enumerate(cases):
                if i == 0 or args.mix:
                    n += 1
                    fresh(native, blood, where if args.file else "", n)
                    for sql in setup:
                        compare(native, blood, "準備", sql)
                got = [compare(native, blood, name, sql) for sql in sqls]
                times.setdefault(name, []).append([sum(x[k] for x in got) for k in range(3)])
                # 書き込みの結果は、次に作り直す前に、計測の外で表の中身を比べて確かめる。
                if args.mix or i == len(cases) - 1:
                    for sql in ["SELECT count(*), sum(id), sum(k), sum(v), max(s), sum(length(s)) FROM t"] + ([] if args.mix else ["SELECT * FROM u ORDER BY k"]):
                        a, b = native.run(sql, []), blood.run(sql, [])
                        if difference(a, b):
                            raise SystemExit(f"{name}: 書き込んだ後の表が違います\n本家: {show(a)}\nBlood: {show(b)}")
    print(f"{args.rows} 行、{runs} 回の中央値、{'ファイル' if args.file else 'メモリ上'}\n")
    print("| 処理 | 本家 (ms) | Blood (ms) | 本家の何倍速いか | 往復込み (ms) |\n|---|---:|---:|---:|---:|")
    for name, t in times.items():
        a, b, c = (statistics.median(x) for x in zip(*t))
        print(f"| {name} | {a:.2f} | {b:.2f} | {a / b:.{1 if a > b else 2}f} | {c:.2f} |")


if __name__ == "__main__":
    main()
