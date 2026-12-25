#!/usr/bin/env python3
"""一括実行 (pkgs/sqlite/batch.blood など) を狙ったファズ。

列の型がそろった表を乱数で作り、同じ文を本家と Blood 版に流して比べる。

    python3 tests/sqlite/bulk.py [--seeds N] [--start N] [--rows N] [--batch N[:K]] [--bin 実行ファイル]

--rows は表を増やす行数の上限。省くと小さい表と大きい表の両方を調べる。--batch も省けば、
小さい表は 3 行ずつの一括実行で (境目を多く通すため)、大きい表は既定の設定で調べる。
"""
import argparse
import random
import sys
import time
from collections import Counter

from check import Blood, Native, build, print_oracle, show
from fuzz import EXPECTED, Query, outcome, reduce

WORDS = ["a", "ab", "abc", "row1", "row10", "abcdefgh", "abcdefghi", "abcdefghz", "", "Z", "あい", "x y"]


class Maker:
    def __init__(self, seed, rows):
        self.r = random.Random(seed)
        self.rows = rows
        self.tables = {}
        self.indexes = []
        self.depth = 0
        self.setup = [s for t in range(self.r.randrange(2, 4)) for s in self.table(f"t{t}")]

    def pick(self, *items):
        return self.r.choice(items)

    def chance(self, p):
        return self.r.random() < p

    def table(self, name):
        cols = [(f"c{i}", self.pick("i", "i", "r", "t")) for i in range(self.r.randrange(2, 6))]
        names = {"i": ["INTEGER", "INT"], "r": ["REAL"], "t": ["TEXT"]}
        defs = [f"{c} {self.pick(*names[k])}{self.pick('', '', '', ' NOT NULL')}" for c, k in cols]
        self.key = self.chance(0.6)
        if self.key:
            cols[0] = ("c0", "i")
            defs[0] = "c0 INTEGER PRIMARY KEY"
        self.tables[name] = cols
        yield f"CREATE TABLE {name}({', '.join(defs)})"
        if self.chance(0.4):
            yield self.index(name)
        if self.chance(0.85):
            n = self.r.randrange(1, self.rows + 1)
            values = ["i" if c == "c0" and self.key else self.series(k, "NOT NULL" in d) for (c, k), d in zip(cols, defs)]
            yield f"WITH RECURSIVE n(i) AS (SELECT {self.pick(1, 1, -5)} UNION ALL SELECT i+{self.pick(1, 1, 3)} FROM n WHERE i<{n}) INSERT INTO {name} SELECT {', '.join(values)} FROM n{self.pick('', '', ' WHERE i%7<>2')}"
        if self.chance(0.6):
            yield self.index(name)

    def index(self, name):
        cols = self.r.sample(self.tables[name], self.r.randrange(1, min(3, len(self.tables[name])) + 1))
        at = f"x{self.r.randrange(1000000)}"
        self.indexes.append(at)
        return f"CREATE {self.pick('', '', '', 'UNIQUE ')}INDEX {at} ON {name}({', '.join(c + self.pick('', '', ' DESC') for c, _ in cols)})"

    def series(self, kind, full):
        """i から作る列。重複や NULL の割合を変える。"""
        m = self.pick(2, 10, 97, 1000, 100003)
        base = f"i*{self.pick(1, 7, 7919)}%{m}"
        text = {"i": base, "r": f"({base})*{self.pick('0.5', '0.1', '1e10')}", "t": f"'{self.pick('', 'x', 'row', 'longer text ')}'||({base})"}[kind]
        return text if full or self.chance(0.6) else f"CASE WHEN i%{self.pick(3, 11)}=1 THEN NULL ELSE {text} END"

    # ---- 型の付いた式。scope は (名前, 型) の並び

    def literal(self, kind):
        if self.chance(0.05):
            return "NULL"
        if kind == "i":
            return str(self.pick(0, 1, 2, 3, 5, 9, 50, 500, -1, 4294967296))
        if kind == "r":
            return self.pick("0.5", "1.0", "2.25", "10.0", "0.1", "-3.5", "1e10")
        return "'" + self.pick(*WORDS) + "'"

    def expr(self, kind, scope, depth=2):
        mine = [c for c, k in scope if k == kind]
        x = self.r.random()
        if depth <= 0 or x < 0.5:
            return self.pick(*mine) if mine and self.chance(0.85) else self.literal(kind)
        a = lambda k=kind: self.expr(k, scope, depth - 1)
        if x < 0.6:
            return f"CASE WHEN {self.predicate(scope, depth - 1)} THEN {a()} ELSE {a()} END"
        if x < 0.65:
            return f"coalesce({a()}, {a()})"
        if x < 0.68:
            return f"nullif({a()}, {a()})"
        if kind == "i":
            return self.pick(f"({a()} + {a()})", f"({a()} - {a()})", f"({a()} * {self.pick(2, 3, -1)})", f"({a()} % {self.pick(7, 10, 0)})", f"({a()} / {self.pick(2, 8, 1000)})", f"length({a('t')})", f"abs({a()})", f"CAST({a('r')} AS INTEGER)", f"({a()} & 15)", f"({self.predicate(scope, 0)})")
        if kind == "r":
            return self.pick(f"({a()} + {a('i')})", f"({a()} * {a()})", f"({a()} - {a()})", f"({a('i')} * 0.5)", f"({a()} / 4.0)", f"abs({a()})", f"CAST({a('i')} AS REAL)", f"round({a()}, 1)")
        return self.pick(f"({a()} || {a('i')})", f"({a()} || {a()})", f"upper({a()})", f"lower({a()})", f"substr({a()}, 2, 3)", f"CAST({a('i')} AS TEXT)", f"typeof({a('i')})", f"trim({a()})")

    def predicate(self, scope, depth=2):
        x = self.r.random()
        kind = self.pick(*[k for _, k in scope])
        a = lambda k=kind: self.expr(k, scope, depth - 1)
        if x < 0.45:
            return f"{a()} {self.pick('=', '=', '<', '<=', '>', '>=', '<>', 'IS', 'IS NOT')} {self.literal(kind) if self.chance(0.6) else a()}"
        if x < 0.5:
            return f"{a()} {self.pick('IS NULL', 'IS NOT NULL')}"
        if x < 0.58:
            return f"{a()} BETWEEN {self.literal(kind)} AND {self.literal(kind)}"
        if x < 0.66:
            return f"{a()} {self.pick('', 'NOT ')}IN ({', '.join(self.literal(kind) for _ in range(self.r.randrange(1, 9)))})"
        if x < 0.7:
            return f"{a('t')} {self.pick('LIKE', 'NOT LIKE', 'GLOB')} {self.pick(*(chr(39) + p + chr(39) for p in ('row1%', '%1%', 'a_c', 'x*', '*9', 'ROW%')))}"
        if x < 0.74:
            return f"{a('i')} {self.pick('=', '<')} {a('r')}"
        if depth > 0 and x < 0.92:
            return f"({self.predicate(scope, depth - 1)} {self.pick('AND', 'AND', 'OR')} {self.predicate(scope, depth - 1)})"
        if depth > 0 and x < 0.95:
            return f"NOT ({self.predicate(scope, depth - 1)})"
        if depth > 0:
            t = self.pick(*self.tables)
            same = [c for c, k in self.tables[t] if k == kind]
            if same:
                return f"{a()} {self.pick('', '', 'NOT ')}IN (SELECT {self.pick(*same)} FROM {t} WHERE {self.predicate(self.tables[t], 0)})"
        return f"{a()} >= {self.literal(kind)}"

    # ---- 問い合わせ

    def source(self, alias):
        t = self.pick(*self.tables)
        if self.chance(0.8):
            return f"{t} {alias}", [(f"{alias}.{c}", k) for c, k in self.tables[t]] + [(f"{alias}.rowid", "i")]
        cols = self.r.sample(self.tables[t], 2)
        if self.chance(0.5):
            return f"(SELECT {'DISTINCT ' if self.chance(0.5) else ''}{cols[0][0]}, {cols[1][0]} FROM {t} WHERE {self.predicate(self.tables[t], 1)}) {alias}", [(f"{alias}.{c}", k) for c, k in cols]
        return f"(SELECT {cols[0][0]} AS g, count(*) AS n, max({cols[1][0]}) AS m FROM {t} GROUP BY {cols[0][0]}) {alias}", [(f"{alias}.g", cols[0][1]), (f"{alias}.n", "i"), (f"{alias}.m", cols[1][1])]

    def core(self):
        text, scope = self.source("a")
        for alias in "bc"[: self.r.choice([0, 0, 1, 1, 2]) if self.rows < 200 else self.r.choice([0, 0, 1])]:
            item, cols = self.source(alias)
            pairs = [(x, y) for x, k in scope for y, j in cols if k == j]
            if not pairs:
                break
            x, y = self.pick(*pairs)
            on = f"{x} = {y}" + (f" AND {self.predicate(cols, 1)}" if self.chance(0.4) else "")
            text += f" {self.pick('JOIN', 'JOIN', 'LEFT JOIN', 'CROSS JOIN')} {item} ON {on}"
            scope = scope + cols
        return text, scope

    def aggregate(self, scope):
        c, k = self.pick(*scope)
        f = self.pick("count", "min", "max", *(["sum", "total", "avg"] if k != "t" else ["count"]))
        inner = self.expr(k, scope, 1) if self.chance(0.3) else c
        return f"{f}({'DISTINCT ' if self.chance(0.12) else ''}{inner})" + (f" FILTER (WHERE {self.predicate(scope, 0)})" if self.chance(0.12) else "")

    def select(self):
        text, scope = self.core()
        where = f" WHERE {self.predicate(scope, 2)}" if self.chance(0.7) else ""
        width = self.r.randrange(1, 4)
        if self.chance(0.5):
            keys = [self.pick(*scope)[0] if self.chance(0.85) else self.expr(self.pick("i", "t"), scope, 1) for _ in range(self.r.randrange(0, 3))]
            out = [self.pick(*keys) if keys and self.chance(0.35) else self.aggregate(scope) if self.chance(0.9) else "count(*)" for _ in range(width)]
            if self.chance(0.15) and text.count(" ") == 1 and "DISTINCT" not in "".join(out):
                # 集約しない列は、本家でもどの行の値か決まっていない。走査の順が決まる 1 つの表に限る。
                out.append(self.pick(*scope)[0])
            sql = f"SELECT {', '.join(out)} FROM {text}{where}"
            if keys:
                sql += f" GROUP BY {', '.join(keys)}" + (f" HAVING count(*) > {self.r.randrange(0, 5)}" if self.chance(0.3) else "")
        else:
            out = [self.expr(self.pick("i", "r", "t"), scope, 2) if self.chance(0.4) else self.pick(*scope)[0] for _ in range(width)]
            sql = f"SELECT {'DISTINCT ' if self.chance(0.25) else ''}{', '.join(out)} FROM {text}{where}"
            if self.rows >= 200 and " JOIN " in text:
                # 多対多の結合は数百万行になりうる。並びをすべて決めて、先頭だけを比べる。
                return Query(sql, out, [(i, str(i + 1), "") for i in range(len(out))], f" LIMIT {self.pick(10, 2500)}")
        keys, limit = [], ""
        if self.chance(0.6):
            order = self.r.sample(range(1, len(out) + 1), self.r.randrange(1, len(out) + 1)) if self.chance(0.4) else range(1, len(out) + 1)
            keys = [(i - 1, str(i), self.pick("", "", " DESC", " NULLS LAST", " DESC NULLS FIRST")) for i in order]
        if self.chance(0.4):
            limit = f" LIMIT {self.pick(0, 1, 3, 10, 70, 2500)}" + (f" OFFSET {self.pick(1, 5, 100)}" if self.chance(0.3) else "")
        return Query(sql, out, keys, limit)

    # ---- 変更

    def change(self):
        t = self.pick(*self.tables)
        cols = self.tables[t]
        x = self.r.random()
        where = f" WHERE {self.predicate(cols, 1)}" if self.chance(0.9) else ""
        if x < 0.32:
            sets = [c for c in self.r.sample(cols, self.r.randrange(1, len(cols))) if c[0] != "c0" or self.chance(0.2)] or [cols[-1]]
            sql = f"UPDATE {t} SET " + ", ".join(f"{c} = {self.expr(k, cols, 1)}" for c, k in sets) + where
        elif x < 0.55:
            sql = f"DELETE FROM {t}{where}"
        elif x < 0.75:
            s = self.pick(*self.tables)
            values = [self.expr(k, self.tables[s], 1) for _, k in cols]
            if self.chance(0.7):
                sql = f"INSERT{self.pick('', '', ' OR IGNORE', ' OR REPLACE')} INTO {t}({', '.join(c for c, _ in cols[1:])}) SELECT {', '.join(values[1:])} FROM {s}{self.pick('', ' ORDER BY 1')} LIMIT {self.rows}"
            else:
                sql = f"INSERT{self.pick('', ' OR IGNORE')} INTO {t} SELECT {', '.join(values)} FROM {s} LIMIT {self.rows}"
        elif x < 0.85:
            rows = ", ".join("(" + ", ".join(self.literal(k) for _, k in cols) + ")" for _ in range(self.r.randrange(1, 4)))
            sql = f"INSERT OR IGNORE INTO {t} VALUES {rows}"
        elif x < 0.9:
            sql = self.index(t)
        elif x < 0.93 and self.indexes:
            sql = f"DROP INDEX IF EXISTS {self.pick(*self.indexes)}"
        elif x < 0.95:
            sql = self.pick("PRAGMA integrity_check", "ANALYZE", "VACUUM", "REINDEX")
            if self.depth:
                sql = "PRAGMA integrity_check"
        else:
            # begin/commit/rollback は入れ子にしない
            self.depth = 1 - self.depth
            sql = "BEGIN" if self.depth else self.pick("COMMIT", "ROLLBACK")
        return [sql, f"SELECT * FROM {t}"] + (["PRAGMA integrity_check"] if self.chance(0.1) else [])


def run(binary, batch, seeds, rows, steps, limit):
    Blood.batch = batch
    native, blood = Native(), Blood(binary)
    began, total, shown, kinds = time.monotonic(), 0, 0, Counter()
    for seed in seeds:
        m = Maker(seed, rows)
        native.new()
        blood.new()
        ops = list(m.setup)
        for _ in range(steps):
            ops += [m.select()] if m.chance(0.65) else m.change()
        done = []
        for sql in ops:
            kind, a, b = outcome(native, blood, sql)
            total += 1
            if kind:
                kinds[kind] += 1
                if kind in EXPECTED:
                    continue
                if shown < limit:
                    shown += 1
                    print(f"\n- seed {seed} [{kind}]")
                    for s in reduce(native, blood, done, sql, kind):
                        print(f"  {s};")
                    print(f"  >> {sql};\n  本家: {show(a)[:600]}\n  Blood: {(b if isinstance(b, str) else show(b))[:600]}")
                break
            if not sql.startswith("SELECT"):
                done.append(sql)
    notes = blood.ask({"notes": True})
    print(f"\n{rows} 行まで、--batch {batch or '既定'}: {total} 文を比較 ({time.monotonic() - began:.1f} 秒): " + (", ".join(f"{k} {n}" for k, n in kinds.most_common()) or "相違なし"))
    if notes:
        print("一括実行の内訳: " + "、".join(f"{k} {n}" for k, n in sorted(notes.items(), key=lambda x: -x[1])[:12]))
    return bool(set(kinds) - EXPECTED)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=150)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--rows", type=int)
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--batch")
    ap.add_argument("--bin")
    ap.add_argument("-n", type=int, default=5)
    args = ap.parse_args()
    print_oracle()
    binary = args.bin or build()
    seeds = range(args.start, args.start + args.seeds)
    plans = [(args.batch, seeds, args.rows)] if args.rows else [(args.batch or "0:3", seeds, 40), (args.batch, seeds[: len(seeds) // 3], 4000)]
    failed = [run(binary, batch, s, rows, args.steps, args.n) for batch, s, rows in plans]
    return 1 if any(failed) else 0


if __name__ == "__main__":
    sys.exit(main())
