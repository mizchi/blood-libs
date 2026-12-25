#!/usr/bin/env python3
"""Blood 版 SQLite と本家 SQLite (Python の sqlite3) に同じ SQL を流し、結果を比べる。

    python3 tests/sqlite/check.py [SUITE ...] [-k 文字列] [-n 表示件数] [--bin 実行ファイル] [--report FILE]

SUITE: differential expression float scalar select1 local (既定、差があれば終了コード 1)
       features (監査。未対応も一致とは数えず、件数を報告する)

比べるもの: 行の順序と値の型 (整数・実数のビット列・文字列・BLOB)、列名、エラーの分類、
changes() / total_changes() / last_insert_rowid()。
"""
import argparse
import hashlib
import json
import os
import re
import selectors
import sqlite3
import struct
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CORPUS = HERE / "corpus"
GATES = ["differential", "expression", "float", "scalar", "select1", "local"]
SUITES = GATES + ["features"]
TIMEOUT = 60
# Blood 版が合わせている本家の版。行の順序や丸めは版によって変わる。
BASELINE = "3.55.0"

CATEGORIES = [
    (r"datatype|cannot store|type mismatch", "datatype"),
    (r"not null", "not-null"),
    (r"unique|primary key constraint", "unique"),
    (r"foreign key", "foreign-key"),
    (r"check constraint", "check"),
    (r"overflow", "overflow"),
    (r"ambiguous", "ambiguous"),
    (r"json", "json"),
    (r"no such|unknown column|cannot drop referenced column", "name"),
    (r"syntax|expected|unsupported|trailing|USING|NATURAL", "syntax"),
]


def category(message):
    for pattern, name in CATEGORIES:
        if re.search(pattern, message, re.I):
            return name
    return "other"


def bits(value):
    return struct.pack(">d", value).hex()


def bind(cell):
    """コーパスのセルを Python の値にする。"""
    if cell is None:
        return None
    ((kind, value),) = cell.items()
    if kind == "i":
        return int(value)
    if kind == "r":
        return float(value.replace("Infinity", "inf"))
    return value if kind == "t" else bytes.fromhex(value)


def wire(value):
    """Python の値を Blood 側へ渡す形にする。"""
    if value is None:
        return None
    if isinstance(value, int):
        return {"i": str(value)}
    if isinstance(value, float):
        return {"r": bits(value)}
    if isinstance(value, str):
        return {"t": value}
    return {"b": bytes(value).hex()}


class Text(bytes):
    """本家の TEXT。不正な UTF-8 もそのまま受け取る。"""


def cell_of(value):
    if isinstance(value, Text):
        try:
            return {"t": value.decode("utf-8")}
        except UnicodeDecodeError:
            return {"x": value.hex()}
    return wire(value)


class Native:
    def __init__(self):
        self.new()

    def new(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None, cached_statements=0)
        self.db.text_factory = Text

    def run(self, sql, params):
        out = {}
        try:
            cur = self.db.execute(sql, params)
            out["rows"] = [[cell_of(v) for v in row] for row in cur.fetchall()]
            out["names"] = [d[0] for d in cur.description or []]
        except sqlite3.Error as e:
            out = {"error": str(e), "code": getattr(e, "sqlite_errorcode", None)}
        except (OverflowError, UnicodeDecodeError) as e:
            out = {"error": f"harness: {e}"}
        cur = self.db.execute("SELECT changes(),total_changes(),last_insert_rowid()")
        out["changes"], out["total"], out["last"] = cur.fetchone()
        return out


class Crash(Exception):
    pass


class Blood:
    # 一括実行を試みる行数の下限。0 なら必ず試み、off なら使わない。
    batch = None

    def __init__(self, binary):
        self.binary = binary
        self.start()

    def start(self):
        self.proc = subprocess.Popen(
            [self.binary, "--lines", *(["--batch", self.batch] if self.batch else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        os.set_blocking(self.proc.stdin.fileno(), False)
        self.poll = selectors.DefaultSelector()
        self.poll.register(self.proc.stdout, selectors.EVENT_READ)

    def ask(self, request):
        """1 行送って 1 行受け取る。相手が読まずに止まっても待ち続けないように、送る間も時間を計る。"""
        rest = memoryview(json.dumps(request).encode() + b"\n")
        self.poll.register(self.proc.stdin, selectors.EVENT_WRITE)
        chunks = []
        end = time.monotonic() + TIMEOUT
        while not (chunks and chunks[-1].endswith(b"\n")):
            left = end - time.monotonic()
            # 出力が続いていても、期限が来たら打ち切る。
            ready = {key.fileobj for key, _ in self.poll.select(left)} if left > 0 else set()
            if not ready:
                self.proc.kill()
                self.proc.wait()
                self.start()
                raise Crash(f"{TIMEOUT} 秒で応答なし")
            if self.proc.stdin in ready:
                try:
                    rest = rest[os.write(self.proc.stdin.fileno(), rest) :]
                except BrokenPipeError:
                    rest = rest[:0]
                if not rest:
                    self.poll.unregister(self.proc.stdin)
            if self.proc.stdout not in ready:
                continue
            data = os.read(self.proc.stdout.fileno(), 1 << 20)
            if not data:
                error = self.proc.stderr.read().decode(errors="replace").strip()
                self.proc.wait()
                self.start()
                raise Crash(f"異常終了 {error[:300]}")
            chunks.append(data)
        return json.loads(b"".join(chunks))

    def new(self):
        self.ask({"new": True})

    def run(self, sql, params):
        return self.ask({"sql": sql, "params": [wire(p) for p in params], "now": time.time_ns() // 1_000_000})


def difference(native, blood, unordered=False):
    """違いの種類を返す。一致すれば None。"""
    if ("error" in native) != ("error" in blood):
        return "error"
    if "error" in native:
        if category(native["error"]) != category(blood["error"]):
            return "category"
    else:
        rows = [native["rows"], blood["rows"]]
        if rows[0] != rows[1] and sorted(map(json.dumps, rows[0])) != sorted(map(json.dumps, rows[1])):
            return "value"
        if native["names"] != blood["names"]:
            return "names"
    for key in ("changes", "total", "last"):
        if native[key] != blood[key]:
            return key
    # 順序は無視されることがあるので、ほかがすべて同じときだけ返す。
    if "error" not in native and not unordered and native["rows"] != blood["rows"]:
        return "order"
    return None


def plan_text(outcome):
    """実行計画は説明文だけを比べる。番号は仮想機械の命令位置なので意味がなく、ブルームフィルタは実装していない。"""
    details = [row[3:] for row in outcome.get("rows", [])]
    outcome["rows"] = [d for d in details if not d[0]["t"].startswith("BLOOM FILTER")]


def show(outcome):
    if "error" in outcome:
        text = "エラー: " + outcome["error"]
    else:
        rows = [
            "|".join("NULL" if c is None else "".join(f"{k}:{v}" for k, v in c.items()) for c in row)
            for row in outcome["rows"]
        ]
        text = f"{outcome['names']} " + " / ".join(rows)
    text += f"  (changes={outcome['changes']} total={outcome['total']} last={outcome['last']})"
    return text if len(text) < 600 else text[:600] + "…"


class Result:
    def __init__(self, id, sql):
        self.id, self.sql = id, sql
        self.kind = None
        self.detail = ""
        self.errors = 0
        self.same_messages = 0
        self.native_error = None
        self.checks = 0


def run_case(native, blood, id, steps, observe=(), fresh=True, unordered=False):
    result = Result(id, steps[-1] if isinstance(steps[-1], str) else steps[-1][0])
    sql = "(接続を作り直すところ)"
    try:
        if fresh:
            native.new()
            blood.new()
        for step in steps:
            for op in [step, *observe]:
                sql, params = (op, []) if isinstance(op, str) else (op[0], [bind(c) for c in op[1:]])
                a = native.run(sql, params)
                b = blood.run(sql, params)
                if sql.lower().startswith("explain query plan"):
                    plan_text(a)
                    plan_text(b)
                result.checks += 1
                if "error" in a:
                    result.native_error = a["error"]
                    if "error" in b:
                        result.errors += 1
                        result.same_messages += a["error"] == b["error"]
                kind = difference(a, b, unordered)
                if kind:
                    result.kind = kind
                    result.sql = sql + (f"  {params}" if params else "")
                    result.detail = f"  本家: {show(a)}\n  Blood: {show(b)}"
                    return result
    except Crash as e:
        result.kind = "crash"
        result.detail = f"  {e}\n  {sql}"
    return result


def lines(name):
    return [json.loads(line) for line in (CORPUS / name).read_text().splitlines()]


def json_suite(native, blood, name, pick):
    for case in lines(f"{name}.jsonl"):
        if pick(case["id"], case):
            steps = case.get("setup", []) + case["steps"]
            yield run_case(native, blood, case["id"], steps, case.get("observe", ()), unordered=case.get("unordered", False))


def query_suite(native, blood, name, pick):
    native.new()
    blood.new()
    for i, sql in enumerate(lines(f"{name}.jsonl")):
        if pick(f"{name}/{i:05}", sql):
            yield run_case(native, blood, f"{name}/{i:05}", [sql], fresh=False)


def logic_text(cell, kind):
    """sqllogictest の表記。"""
    if cell is None:
        return "NULL"
    ((k, v),) = cell.items()
    if kind == "I":
        return v if k == "i" else str(int(struct.unpack(">d", bytes.fromhex(v))[0])) if k == "r" else "0"
    if kind == "R":
        return "%.3f" % (float(v) if k == "i" else struct.unpack(">d", bytes.fromhex(v))[0])
    text = v if k != "r" else repr(struct.unpack(">d", bytes.fromhex(v))[0])
    return "".join(c if " " <= c <= "~" else "@" for c in text) or "(empty)"


def logic_suite(native, blood, pick):
    """sqllogictest。知らない指示は読み飛ばさずに失敗させる。"""
    native.new()
    blood.new()
    records = re.split(r"\n{2,}", (CORPUS / "select1.test").read_text().strip())
    for number, record in enumerate(records):
        body = [line for line in record.split("\n") if not line.startswith("#")]
        if not body or body == ["hash-threshold 8"]:
            continue
        head = body[0].split()
        id = f"select1/{number:05}"
        if head[0] == "statement" and head[1:] in (["ok"], ["error"]):
            result = run_case(native, blood, id, ["\n".join(body[1:])], fresh=False)
            if (result.native_error is not None) != (head[1] == "error"):
                raise SystemExit(f"{id}: 本家の結果が記録と違います")
            yield result
            continue
        if head[0] != "query" or len(head) not in (3, 4) or head[2] not in ("nosort", "rowsort", "valuesort") or "----" not in body:
            raise SystemExit(f"{id}: 解釈できない指示 {body[0]}")
        if not pick(id, "\n".join(body)):
            continue
        cut = body.index("----")
        sql, expected = "\n".join(body[1:cut]), body[cut + 1 :]
        result = run_case(native, blood, id, [sql], fresh=False, unordered=head[2] != "nosort")
        if result.kind is None:
            rows = [[logic_text(c, k) for c, k in zip(row, head[1])] for row in blood.run(sql, [])["rows"]]
            if head[2] == "rowsort":
                rows.sort()
            values = [v for row in rows for v in row]
            if head[2] == "valuesort":
                values.sort()
            if len(expected) == 1 and " values hashing to " in expected[0]:
                digest = hashlib.md5("".join(v + "\n" for v in values).encode()).hexdigest()
                values = [f"{len(values)} values hashing to {digest}"]
            if values != expected:
                result.kind, result.detail = "record", f"  記録: {expected}\n  Blood: {values}"
        yield result


def print_oracle():
    source = sqlite3.connect(":memory:").execute("SELECT sqlite_source_id()").fetchone()[0]
    print(f"本家 SQLite {sqlite3.sqlite_version} ({source[:40]})", flush=True)
    if sqlite3.sqlite_version != BASELINE:
        print(f"注意: 基準は {BASELINE} です。版の違いによる差が出ることがあります", file=sys.stderr)
    return source


def build():
    out = ROOT / "dist" / "sqlite"
    out.parent.mkdir(exist_ok=True)
    env = dict(os.environ, PATH=f"{Path.home()}/.blood/bin:{os.environ['PATH']}")
    subprocess.run(["blood", "build", "--release", "playground.sqlite.main", "-o", str(out)], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
    return str(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suites", nargs="*", metavar="SUITE")
    parser.add_argument("-k", default="", help="識別子か SQL に含まれる文字列で絞る")
    parser.add_argument("-n", type=int, default=10, help="表示する相違の数")
    parser.add_argument("--bin", help="ビルド済みの実行ファイル")
    parser.add_argument("--batch", help="一括実行を試みる行数の下限 (0 なら必ず試みる)")
    parser.add_argument("--report", help="結果を書く JSON ファイル")
    args = parser.parse_args()
    unknown = set(args.suites) - set(SUITES)
    if unknown:
        parser.error(f"知らないスイート: {', '.join(sorted(unknown))}")
    source = print_oracle()
    Blood.batch = args.batch
    blood = Blood(args.bin or build())
    native = Native()
    pick = lambda id, case: args.k in id or args.k in (case if isinstance(case, str) else json.dumps(case, ensure_ascii=False))
    failed = False
    report = {"sqlite_version": sqlite3.sqlite_version, "sqlite_source_id": source, "suites": {}}
    for name in args.suites or GATES:
        began = time.monotonic()
        if name in ("differential", "features", "local"):
            results = json_suite(native, blood, name, pick)
        elif name == "select1":
            results = logic_suite(native, blood, pick)
        else:
            results = query_suite(native, blood, name, pick)
        results = list(results)
        bad = [r for r in results if r.kind]
        kinds = Counter(r.kind for r in bad)
        errors = sum(r.errors for r in results)
        same = sum(r.same_messages for r in results)
        print(f"\n{name}: {len(results) - len(bad)}/{len(results)} 一致、{sum(r.checks for r in results)} 文を比較 ({time.monotonic() - began:.1f} 秒)")
        if errors:
            print(f"  エラー文言の完全一致 {same}/{errors}")
        if bad:
            print("  相違: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
        for r in bad[: args.n]:
            print(f"\n- {r.id} [{r.kind}]\n  {r.sql}\n{r.detail}")
        failed |= bool(bad) and name in GATES
        report["suites"][name] = {
            "cases": len(results),
            "matched": len(results) - len(bad),
            "statements": sum(r.checks for r in results),
            "error_messages": {"compared": errors, "identical": same},
            "differences": [{"id": r.id, "kind": r.kind, "sql": r.sql} for r in bad],
        }
    if args.batch == "0":
        notes = blood.ask({"notes": True})
        print("\n一括実行の内訳: " + "、".join(f"{k} {n}" for k, n in sorted(notes.items(), key=lambda x: -x[1])))
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
