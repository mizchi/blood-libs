#!/usr/bin/env python3
"""乱数で作った SQL を本家と Blood 版に流し、違いを探す。

    python3 tests/sqlite/fuzz.py [--seeds 200] [--start 0] [--bin 実行ファイル] [-n 表示件数]

1 つの乱数の種ごとに表・索引・行を作り、問い合わせと更新を交互に流す。違いが見つかれば、
その表を作る文と一緒に表示する。直したら tests/sqlite/corpus/local.jsonl に最小の例を足す。

行の順序だけが違うもの (order) は、ORDER BY のない問い合わせの経路の違いなので、別に数える。
ORDER BY があれば、並べ替えの列が同順位の行どうしが入れ替わった場合だけを order とする。
"""
import argparse
import json
import random
import re
import sys
import time
from collections import Counter

from check import Blood, Crash, Native, build, difference, print_oracle, show

TEXTS = ["a", "A", "b", "ab", "B ", "", "10", "2", "1e1", " 3", "x%y", "あ", "é"]
AGGREGATES = ["count", "sum", "total", "avg", "min", "max", "group_concat"]


class Query(str):
    """問い合わせと、その並べ替えの指定。out は出力列の式、keys は (出力列の番号, 書き方, 向きや照合順序) の並び。"""

    def __new__(cls, body, out, keys, limit=""):
        self = super().__new__(cls, body + (" ORDER BY " + ", ".join(k + how for _, k, how in keys) if keys else "") + limit)
        self.body, self.out, self.keys, self.limit = body, out, keys, limit
        return self

    def unlimited(self):
        return Query(self.body, self.out, self.keys)


class Maker:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.tables = {}
        self.setup = []
        # rowid が最大値に達すると次の rowid は乱数になるので、INTEGER PRIMARY KEY があれば最大値を使わない。
        self.big = "9223372036854775807"
        self.make_schema()

    def pick(self, *items):
        return self.r.choice(items)

    def chance(self, p):
        return self.r.random() < p

    # ---- 表と行

    def make_schema(self):
        r = self.r
        for t in range(r.randrange(2, 5)):
            name = f"t{t}"
            cols = [f"c{i}" for i in range(r.randrange(2, 6))]
            defs = []
            for c in cols:
                kind = self.pick("INTEGER", "INT", "TEXT", "REAL", "NUMERIC", "BLOB", "")
                extra = self.pick("", "", "", " COLLATE NOCASE", " COLLATE RTRIM", " DEFAULT 5", " NOT NULL DEFAULT 'd'")
                defs.append(f"{c} {kind}{extra}".strip())
            tail = ""
            style = r.random()
            if style < 0.35:
                defs[0] = f"{cols[0]} INTEGER PRIMARY KEY"
                self.big = "4294967296"
            elif style < 0.5:
                key = r.sample(cols, min(len(cols), r.randrange(1, 3)))
                defs.append(f"PRIMARY KEY({', '.join(key)})")
                tail = " WITHOUT ROWID" if self.chance(0.7) else ""
            elif style < 0.6:
                defs.append(f"UNIQUE({', '.join(r.sample(cols, 2))})")
            if self.chance(0.15):
                defs.insert(len(cols), f"g AS ({self.pick(*cols)} || 'g') {self.pick('', 'STORED')}")
            self.setup.append(f"CREATE TABLE {name}({', '.join(defs)}){tail}")
            self.tables[name] = cols
            for i in range(r.choice([0, 0, 1, 1, 2, 3])):
                keys = [f"{c}{self.pick('', '', ' DESC', ' COLLATE NOCASE')}" for c in r.sample(cols, r.randrange(1, min(4, len(cols) + 1)))]
                if self.chance(0.1):
                    keys[0] = f"{self.pick('abs', 'length', 'lower')}({cols[-1]})"
                where = f" WHERE {self.pick(*cols)} {self.pick('IS NOT NULL', '> 3', '= 2')}" if self.chance(0.15) else ""
                self.setup.append(f"CREATE INDEX {name}_{i} ON {name}({', '.join(keys)}){where}")
            for _ in range(r.randrange(1, 4)):
                rows = ", ".join("(" + ", ".join(self.value() for _ in cols) + ")" for _ in range(r.randrange(1, 9)))
                self.setup.append(f"INSERT OR IGNORE INTO {name}({', '.join(cols)}) VALUES {rows}")
        if self.chance(0.3):
            self.setup.append("ANALYZE")

    def value(self):
        x = self.r.random()
        if x < 0.12:
            return "NULL"
        if x < 0.62:
            return str(self.r.randrange(-1, 7))
        if x < 0.72:
            return self.pick("0.5", "1.0", "2.5", "-3.25", "1e3", "9007199254740993", self.big)
        if x < 0.95:
            return "'" + self.pick(*TEXTS) + "'"
        return self.pick("x''", "x'61'", "x'00ff'")

    # ---- 式。scope は使える列名の並び。

    def expr(self, scope, depth=2):
        x = self.r.random()
        if depth <= 0 or x < 0.4:
            return self.pick(*scope) if scope and self.chance(0.75) else self.value()
        a, b = (lambda: self.expr(scope, depth - 1)), (lambda: self.expr(scope, depth - 1))
        if x < 0.55:
            return f"({a()} {self.pick('+', '-', '*', '/', '%', '||', '&', '|', '<<')} {b()})"
        if x < 0.65:
            return self.predicate(scope, depth - 1)
        if x < 0.72:
            return f"CASE WHEN {self.predicate(scope, depth - 1)} THEN {a()} ELSE {b()} END"
        if x < 0.78:
            return f"CAST({a()} AS {self.pick('INTEGER', 'TEXT', 'REAL', 'NUMERIC', 'BLOB')})"
        if x < 0.92:
            return self.pick(
                lambda: f"coalesce({a()}, {b()})", lambda: f"typeof({a()})", lambda: f"length({a()})", lambda: f"abs({a()})",
                lambda: f"upper({a()})", lambda: f"substr({a()}, {self.r.randrange(-3, 4)}, 2)", lambda: f"nullif({a()}, {b()})",
                lambda: f"max({a()}, {b()})", lambda: f"min({a()}, {b()})", lambda: f"quote({a()})", lambda: f"round({a()}, 1)",
                lambda: f"instr({a()}, {b()})", lambda: f"hex({a()})", lambda: f"iif({a()}, {b()}, 1)",
            )()
        if x < 0.97:
            return f"({self.scalar_query(scope, depth - 1)})"
        return f"-{a()}" if self.chance(0.5) else f"({a()} COLLATE {self.pick('NOCASE', 'BINARY', 'RTRIM')})"

    def predicate(self, scope, depth=2):
        x = self.r.random()
        a = lambda: self.expr(scope, depth - 1)
        if x < 0.45:
            return f"{a()} {self.pick('=', '=', '=', '<', '<=', '>', '>=', '<>', 'IS', 'IS NOT')} {a()}"
        if x < 0.53:
            return f"{a()} {self.pick('IS NULL', 'IS NOT NULL', 'ISNULL')}"
        if x < 0.6:
            return f"{a()} {self.pick('', 'NOT ')}BETWEEN {a()} AND {a()}"
        if x < 0.7:
            return f"{a()} {self.pick('', 'NOT ')}IN ({', '.join(self.value() for _ in range(self.r.randrange(1, 4)))})"
        if x < 0.75:
            return f"{a()} {self.pick('LIKE', 'NOT LIKE', 'GLOB')} {self.pick(chr(39) + 'a%' + chr(39), chr(39) + '%1%' + chr(39), chr(39) + '_' + chr(39), chr(39) + 'a*' + chr(39))}"
        if depth > 0 and x < 0.93:
            return f"({self.predicate(scope, depth - 1)} {self.pick('AND', 'AND', 'OR')} {self.predicate(scope, depth - 1)})"
        if depth > 0 and x < 0.96:
            return f"NOT ({self.predicate(scope, depth - 1)})"
        if depth > 0:
            t = self.pick(*self.tables)
            inner = [f"z.{c}" for c in self.tables[t]]
            if self.chance(0.5):
                return f"{a()} {self.pick('', 'NOT ')}IN (SELECT {self.pick(*inner)} FROM {t} z WHERE {self.predicate(inner + scope, 0)})"
            return f"{self.pick('', 'NOT ')}EXISTS (SELECT 1 FROM {t} z WHERE {self.predicate(inner + scope, 0)})"
        return f"{a()} = {a()}"

    def scalar_query(self, scope, depth):
        t = self.pick(*self.tables)
        inner = [f"y.{c}" for c in self.tables[t]]
        where = f" WHERE {self.predicate(inner + scope, depth)}" if self.chance(0.7) else ""
        if self.chance(0.6):
            return f"SELECT {self.pick('count', 'max', 'min', 'total')}({self.pick(*inner)}) FROM {t} y{where}"
        return f"SELECT {self.pick(*inner)} FROM {t} y{where} ORDER BY {', '.join(inner)} LIMIT 1"

    # ---- 問い合わせ

    def source(self, alias, depth):
        """FROM の 1 項と、その列名"""
        x = self.r.random()
        t = self.pick(*self.tables)
        if x < 0.78 or depth <= 0:
            return f"{t} {alias}", [f"{alias}.{c}" for c in self.tables[t]]
        if x < 0.9:
            cols = [f"{c}" for c in self.r.sample(self.tables[t], 2)]
            where = f" WHERE {self.predicate(self.tables[t], 1)}" if self.chance(0.5) else ""
            return f"(SELECT {'DISTINCT ' if self.chance(0.2) else ''}{', '.join(cols)} FROM {t}{where}) {alias}", [f"{alias}.{c}" for c in cols]
        if x < 0.95:
            g, v = self.r.sample(self.tables[t], 2)
            return f"(SELECT {g} AS g, count(*) AS n, max({v}) AS m FROM {t} GROUP BY {g}) {alias}", [f"{alias}.g", f"{alias}.n", f"{alias}.m"]
        rows = ", ".join(f"({self.value()}, {self.value()})" for _ in range(self.r.randrange(1, 4)))
        return f"(VALUES {rows}) {alias}", [f"{alias}.column1", f"{alias}.column2"]

    def from_clause(self, depth):
        text, scope = self.source("a", depth)
        for i in range(self.r.choice([0, 0, 0, 1, 1, 1, 2, 3])):
            alias = "bcde"[i]
            item, cols = self.source(alias, depth)
            how = self.pick(",", " JOIN", " JOIN", " LEFT JOIN", " LEFT JOIN", " CROSS JOIN", " RIGHT JOIN", " FULL JOIN")
            text += f"{how} {item}"
            if how != ",":
                on = f"{self.pick(*scope)} = {self.pick(*cols)}" if self.chance(0.7) else self.predicate(scope + cols, 1)
                if self.chance(0.2):
                    on += f" AND {self.predicate(scope + cols, 0)}"
                text += f" ON {on}"
            scope = scope + cols
        return text, scope

    def core(self, depth, width=None):
        text, scope = self.from_clause(depth)
        grouped = self.chance(0.25)
        where = f" WHERE {self.predicate(scope, 2)}" if self.chance(0.7) else ""
        width = width or self.r.randrange(1, 4)
        if grouped:
            keys = [self.pick(*scope) if self.chance(0.85) else self.expr(scope, 1) for _ in range(self.r.randrange(0, 3))]
            out = []
            for _ in range(width):
                if keys and self.chance(0.4):
                    out.append(self.pick(*keys))
                else:
                    f = self.pick(*AGGREGATES)
                    d = "DISTINCT " if self.chance(0.2) else ""
                    fil = f" FILTER (WHERE {self.predicate(scope, 0)})" if self.chance(0.15) else ""
                    out.append(f"{f}({d}{self.pick(*scope)}){fil}" if self.chance(0.9) else "count(*)")
            group = f" GROUP BY {', '.join(keys)}" if keys else ""
            having = f" HAVING count(*) > {self.r.randrange(0, 3)}" if keys and self.chance(0.3) else ""
            return f"SELECT {', '.join(out)} FROM {text}{where}{group}{having}", out
        out = [self.pick(*scope) if self.chance(0.6) else self.expr(scope, 2) for _ in range(width)]
        if self.chance(0.12):
            f = self.pick("row_number()", "rank()", "dense_rank()", f"sum({self.pick(*scope)})", f"count({self.pick(*scope)})", f"lag({self.pick(*scope)})", f"first_value({self.pick(*scope)})", f"group_concat({self.pick(*scope)})", "ntile(3)")
            part = f"PARTITION BY {self.pick(*scope)} " if self.chance(0.5) else ""
            frame = self.pick("", "", " ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING", " GROUPS CURRENT ROW", " RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW EXCLUDE TIES")
            order = ", ".join(scope)
            out[-1] = f"{f} OVER ({part}ORDER BY {order}{frame if '(' in f and f[-2] != '(' else ''})"
        distinct = "DISTINCT " if self.chance(0.12) else ""
        return f"SELECT {distinct}{', '.join(out)} FROM {text}{where}", out

    def select(self):
        if self.chance(0.12):
            width = self.r.randrange(1, 3)
            cores = [self.core(1, width) for _ in range(self.r.randrange(2, 4))]
            sql = cores[0][0]
            for p, _ in cores[1:]:
                sql += f" {self.pick('UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT')} {p}"
            # 列ごとに、各 SELECT の式を並べて持つ。
            keys, out = [(i, str(i + 1)) for i in range(width)], [", ".join(e) for e in zip(*(o for _, o in cores), strict=True)]
        else:
            sql, out = self.core(1)
            keys = [(i, str(i + 1) if self.chance(0.6) else e) for i, e in enumerate(out) if not e.lstrip("-").replace(".", "").isdigit()]
        order = [(i, k, self.pick("", "", " DESC", " NULLS LAST", " COLLATE NOCASE")) for i, k in keys] if keys and self.chance(0.5) else []
        limit = f" LIMIT {self.r.randrange(0, 8)}" + (f" OFFSET {self.r.randrange(0, 4)}" if self.chance(0.5) else "") if self.chance(0.2) else ""
        return Query(sql, out, order, limit)

    def change(self):
        t = self.pick(*self.tables)
        cols = self.tables[t]
        x = self.r.random()
        conflict = self.pick("", "", " OR IGNORE", " OR REPLACE", " OR FAIL", " OR ABORT")
        where = f" WHERE {self.predicate(cols, 1)}" if self.chance(0.85) else ""
        if x < 0.45:
            c = self.r.sample(cols, self.r.randrange(1, len(cols)))
            sql = f"UPDATE{conflict} {t} SET " + ", ".join(f"{k} = {self.expr(cols, 1)}" for k in c) + where
        elif x < 0.65:
            sql = f"DELETE FROM {t}{where}"
        elif x < 0.85:
            rows = ", ".join("(" + ", ".join(self.value() for _ in cols) + ")" for _ in range(self.r.randrange(1, 5)))
            sql = f"INSERT{conflict} INTO {t}({', '.join(cols)}) VALUES {rows}"
        else:
            sql = f"INSERT{conflict} INTO {t}({', '.join(cols)}) SELECT {', '.join(self.expr(['s.' + c for c in self.tables['t0']], 1) for _ in cols)} FROM t0 s"
        if self.chance(0.2):
            sql += " RETURNING *"
        return [sql, f"SELECT * FROM {t}"]


# order: 行の順序だけの違い。random: 本家が乱数で決める rowid に触れた。どちらも件数は表示する。
EXPECTED = {"order", "random"}


def outcome(native, blood, sql):
    a = native.run(sql, [])
    try:
        b = blood.run(sql, [])
    except Crash as e:
        return "crash", a, str(e)
    kind = difference(a, b)
    if kind in ("order", "value") and isinstance(sql, Query):
        kind = excuse(native, blood, sql, a["rows"], b["rows"], kind)
    return kind, a, b


# 連結の順を SQL が決めていない group_concat。ウィンドウ関数のほうは ORDER BY で順序が決まる。
LOOSE_CONCAT = re.compile(r"group_concat\((?:DISTINCT )?[\w.]+\)(?! OVER )")
FIXED_CONCAT = re.compile(r"group_concat\([\w.]+\) OVER ")


def shape_of(sql):
    """行を比べる形にする関数。順序が決まっていない group_concat の列だけは、連結の順を問わない。

    複合 SELECT で両方が同じ列に来ると、行からはどちらか分からない。違いを見逃さないほうを選び、そのまま比べる。
    """
    loose = [bool(LOOSE_CONCAT.search(e)) and not FIXED_CONCAT.search(e) for e in sql.out]

    def shape(row):
        out = []
        for free, c in zip(loose, row, strict=True):
            text = c and (c["t"].encode() if "t" in c else bytes.fromhex(c["x"]) if "x" in c else None)
            out.append(sorted(p.hex() for p in text.split(b",")) if free and text is not None else c)
        return json.dumps(out)

    return shape, loose


def excuse(native, blood, sql, a, b, kind):
    """SQL が決めていない順序の違いなら order、そうでなければ元の種類か sort を返す。"""
    shape, loose = shape_of(sql)
    rows = [[shape(r) for r in x] for x in (a, b)]
    if sql.limit and kind == "value":
        # LIMIT で残る行が違うだけなら、全体は同じで、残った行もその中にある。
        whole = sql.unlimited()
        other, all, _ = outcome(native, blood, whole)
        if other not in (None, "order") or "error" in all or len(a) != len(b) or Counter(rows[1]) - Counter(map(shape, all["rows"])):
            return kind
    elif Counter(rows[0]) != Counter(rows[1]):
        return kind
    if not sql.keys or any(loose[i] for i, _, _ in sql.keys):
        return "order"
    ranks = ranks_of(native, sql)
    return "order" if [ranks.get(json.dumps(r)) for r in a] == [ranks.get(json.dumps(r)) for r in b] else "sort"


def ranks_of(native, sql):
    """出力の行から、ORDER BY での順位を引く表。本家に数えさせるので、照合順序や型の扱いも本家と同じになる。"""
    names = ", ".join(f"k{i}" for i in range(len(sql.out)))
    order = ", ".join(f"k{i}{how}" for i, _, how in sql.keys)
    got = native.run(f"WITH q({names}) AS ({sql.body}) SELECT *, dense_rank() OVER (ORDER BY {order}) FROM q", [])
    if "error" in got:
        raise SystemExit(f"順位を数えられません: {sql}\n{got['error']}")
    return {json.dumps(r[:-1]): r[-1]["i"] for r in got["rows"]}


def random_rowid(native, done, sql):
    """最大の rowid の次は本家も乱数で選ぶ。やり直すと本家の結果が変わるなら比べられない。"""
    seen = []
    for _ in range(2):
        native.new()
        for s in done:
            native.run(s, [])
        seen.append(native.run(sql, []))
    return seen[0] != seen[1]


def reduce(native, blood, done, sql, kind):
    """同じ種類の違いが残る限り、前の文を削る。"""

    def fails(steps):
        native.new()
        blood.new()
        for s in steps:
            if outcome(native, blood, s)[0]:
                return False
        return outcome(native, blood, sql)[0] == kind

    if not fails(done):
        return done
    size = max(1, len(done) // 2)
    while size:
        at = 0
        while at < len(done):
            less = done[:at] + done[at + size :]
            if fails(less):
                done = less
            else:
                at += size
        size //= 2
    return done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--bin")
    ap.add_argument("--batch", help="一括実行を試みる行数の下限 (0 なら必ず試みる)")
    ap.add_argument("-n", type=int, default=5)
    ap.add_argument("--order", action="store_true", help="順序だけの違いも表示する")
    args = ap.parse_args()
    print_oracle()
    Blood.batch = args.batch
    native, blood = Native(), Blood(args.bin or build())
    kinds, shown, total, errors, began = Counter(), 0, 0, 0, time.monotonic()
    for seed in range(args.start, args.start + args.seeds):
        m = Maker(seed)
        native.new()
        blood.new()
        ops = list(m.setup)
        for _ in range(args.steps):
            ops += [m.select()] if m.chance(0.85) else m.change()
        done = []
        for sql in ops:
            kind, a, b = outcome(native, blood, sql)
            total += 1
            errors += "error" in a
            changes = not sql.startswith("SELECT")
            if kind:
                if kind != "order" and random_rowid(native, done, sql):
                    kind = "random"
                kinds[kind] += 1
                if shown < args.n and (kind not in EXPECTED or args.order):
                    shown += 1
                    print(f"\n- seed {seed} [{kind}]")
                    for s in reduce(native, blood, done, sql, kind):
                        print(f"  {s};")
                    print(f"  >> {sql};\n  本家: {show(a)}\n  Blood: {b if isinstance(b, str) else show(b)}")
                break
            if changes:
                done.append(sql)
    print(f"\n{total} 文 (エラー {errors}) を比較 ({time.monotonic() - began:.1f} 秒): " + (", ".join(f"{k} {n}" for k, n in kinds.most_common()) or "相違なし"))
    return 1 if set(kinds) - EXPECTED else 0


if __name__ == "__main__":
    sys.exit(main())
