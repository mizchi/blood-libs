#!/usr/bin/env python3
"""ファイルの読み書きを本家 SQLite と突き合わせる。

同じファイルを両者が交互に書き換え、内容と integrity_check を比べる。
ロックの競合、他の接続のコミットの取り込み、残ったジャーナルからの復旧も確かめる。
"""
import argparse
import json
import pathlib
import random
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]


class Blood:
    """`sqlite --lines` と 1 行ずつやり取りする。"""

    # check.py の Blood.batch と同じ
    batch = None

    def __init__(self, binary, path):
        self.p = subprocess.Popen([binary, "--lines", *(["--batch", self.batch] if self.batch else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.opened = self.send({"new": True, "path": str(path)})

    def send(self, request):
        self.p.stdin.write(json.dumps(request) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError(f"Blood 版が異常終了しました: {request}")
        return json.loads(line)

    def run(self, sql, *params):
        r = self.send({"sql": sql, "params": [encode(p) for p in params]})
        if r.get("error"):
            return "error", r["code"], r["error"]
        return [tuple(decode(c) for c in row) for row in r["rows"]]

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def encode(v):
    if v is None:
        return None
    if isinstance(v, int):
        return {"i": str(v)}
    if isinstance(v, float):
        return {"r": struct.pack(">d", v).hex()}
    if isinstance(v, bytes):
        return {"b": v.hex()}
    return {"t": v}


def decode(c):
    if c is None:
        return None
    if "i" in c:
        return int(c["i"])
    if "r" in c:
        return struct.unpack(">d", bytes.fromhex(c["r"]))[0]
    if "b" in c:
        return bytes.fromhex(c["b"])
    return c["t"] if "t" in c else ("x", c["x"])  # x は UTF-8 でない文字列


def native(path, timeout=0.0):
    con = sqlite3.connect(path, isolation_level=None, timeout=timeout)
    return con


def native_run(con, sql, *params):
    try:
        return con.execute(sql, params).fetchall()
    except sqlite3.Error as e:
        return "error", getattr(e, "sqlite_errorcode", 0) & 0xFF, str(e)


TABLES = ["t", "w", "p"]
SCHEMA = [
    "CREATE TABLE t(id INTEGER PRIMARY KEY, n, s TEXT, b BLOB)",
    "CREATE INDEX tn ON t(n)",
    "CREATE UNIQUE INDEX ts ON t(s DESC, n)",
    "CREATE TABLE w(k TEXT, v, x, PRIMARY KEY(k, v)) WITHOUT ROWID",
    "CREATE INDEX wx ON w(x)",
    "CREATE TABLE p(a, b REAL)",
    "CREATE INDEX pa ON p(a) WHERE b > 10",
]


def random_change(rng):
    """両者に渡す変更文と引数を作る。大きな値はあふれページを通る。"""
    size = rng.choice([0, 3, 20, 200, 2000, 9000])
    text = "".join(rng.choice("abcdefgh あいう") for _ in range(size // 2 + 1))
    blob = rng.randbytes(size)
    n = rng.choice([None, rng.randrange(50), rng.randrange(-(2**63), 2**63), rng.random() * 100, "x"])
    k = rng.randrange(400)
    return rng.choice(
        [
            ("INSERT OR REPLACE INTO t VALUES(?,?,?,?)", (k, n, text, blob)),
            ("INSERT OR IGNORE INTO t(n,s,b) VALUES(?,?,?)", (n, text, blob)),
            ("INSERT OR REPLACE INTO w VALUES(?,?,?)", (text[:40], k, blob)),
            ("INSERT OR IGNORE INTO w VALUES(?,?,?)", (str(k), 1, n)),
            ("INSERT INTO p VALUES(?,?)", (text[:200], k / 3)),
            ("WITH RECURSIVE c(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM c WHERE i<?) INSERT INTO p SELECT 'r'||i, i FROM c", (k,)),
            ("DELETE FROM t WHERE id BETWEEN ? AND ?", (k, k + rng.randrange(60))),
            ("DELETE FROM w WHERE x IS NULL OR v < ?", (rng.randrange(100),)),
            ("DELETE FROM p WHERE rowid % ? = 0", (rng.randrange(2, 9),)),
            ("UPDATE t SET s = s || ?, n = id WHERE id % 7 = ?", (text[:300], rng.randrange(7))),
            ("UPDATE OR REPLACE w SET v = v + 1, x = ? WHERE v % 5 = ?", (blob[:500], rng.randrange(5))),
        ]
    )


def dump(run):
    out = [run("SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY rowid")]
    for t in TABLES:
        out.append(run(f"SELECT {'*' if t == 'w' else 'rowid, *'} FROM {t}"))
    out.append(run("SELECT n, id FROM t INDEXED BY tn ORDER BY n, id"))
    out.append(run("SELECT x, k, v FROM w INDEXED BY wx ORDER BY x, k, v"))
    return out


def exchange(binary, folder, seed, steps):
    """同じ変更を別々のファイルへ加え、途中でファイルを取り替えながら比べる。"""
    rng = random.Random(seed)
    a, b = folder / f"native{seed}.db", folder / f"blood{seed}.db"
    page = rng.choice([512, 1024, 4096, 8192, 65536])
    con, blood = native(a), Blood(binary, b)
    done = 0
    for sql in [f"PRAGMA page_size={page}", *SCHEMA]:
        x, y = native_run(con, sql), blood.run(sql)
        assert x == y or sql.startswith("PRAGMA"), (seed, sql, x, y)
    while done < steps:
        batch = [random_change(rng) for _ in range(rng.randrange(1, 40))]
        grouped = rng.random() < 0.5
        end = rng.choice(["COMMIT", "COMMIT", "ROLLBACK"])
        ops = [("BEGIN", ())] * grouped + batch + [(end, ())] * grouped
        if rng.random() < 0.15:
            ops.append((rng.choice(["VACUUM", "REINDEX", "ANALYZE", "DROP INDEX IF EXISTS tn", "CREATE INDEX IF NOT EXISTS tn ON t(n)"]), ()))
        for sql, params in ops:
            x, y = native_run(con, sql, *params), blood.run(sql, *params)
            if isinstance(x, tuple) and isinstance(y, tuple):
                x, y = x[1:], (y[1] & 0xFF, y[2])
            assert x == y, (seed, done, sql, str(x)[:300], str(y)[:300])
        done += len(batch)
        for sql in ["CREATE INDEX IF NOT EXISTS tn ON t(n)"]:
            assert native_run(con, sql) == blood.run(sql), (seed, sql)
        x, y = dump(lambda q: native_run(con, q)), dump(blood.run)
        assert x == y, (seed, done, "内容が違います")
        for path in (a, b):
            check = native(path)
            r = check.execute("PRAGMA integrity_check").fetchall()
            check.close()
            assert r == [("ok",)], (seed, done, path.name, r)
        assert blood.run("PRAGMA integrity_check") == [("ok",)], (seed, done, blood.run("PRAGMA integrity_check"))
        # 書いた側を入れ替える。以後は互いが相手の作ったファイルを書き換える。
        con.close()
        blood.close()
        a, b = b, a
        con, blood = native(a), Blood(binary, b)
        assert not blood.opened.get("error"), (seed, blood.opened)
    con.close()
    blood.close()
    return done


def locking(binary, folder):
    path = folder / "lock.db"
    con = native(path)
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES(1)")
    blood = Blood(binary, path)
    assert blood.run("SELECT * FROM t") == [(1,)]
    con.execute("INSERT INTO t VALUES(2)")
    assert blood.run("SELECT * FROM t") == [(1,), (2,)], "他の接続のコミットが見えません"

    con.execute("BEGIN IMMEDIATE")
    assert blood.run("SELECT count(*) FROM t") == [(2,)], "RESERVED の間も読めるはずです"
    assert blood.run("INSERT INTO t VALUES(3)") == ("error", 5, "database is locked")
    con.execute("COMMIT")
    assert blood.run("INSERT INTO t VALUES(3)") == []
    assert con.execute("SELECT count(*) FROM t").fetchall() == [(3,)]

    con.execute("BEGIN EXCLUSIVE")
    assert blood.run("SELECT count(*) FROM t") == ("error", 5, "database is locked")
    con.execute("COMMIT")

    # 読み取り中の接続があればコミットできない。
    con.execute("BEGIN")
    con.execute("SELECT * FROM t").fetchall()
    assert blood.run("INSERT INTO t VALUES(4)") == ("error", 5, "database is locked")
    con.execute("COMMIT")
    assert blood.run("SELECT count(*) FROM t") == [(3,)]

    # トランザクションの途中で他の接続が書いたら、上書きせずに失敗する。
    assert blood.run("BEGIN") == []
    assert blood.run("INSERT INTO t VALUES(5)") == []
    con.execute("INSERT INTO t VALUES(6)")
    assert blood.run("COMMIT") == ("error", 5, "database is locked")
    assert blood.run("ROLLBACK") == []
    assert blood.run("SELECT x FROM t") == [(1,), (2,), (3,), (6,)]

    # 定義の変更も取り込む。
    con.execute("ALTER TABLE t ADD COLUMN y DEFAULT 7")
    assert blood.run("SELECT y FROM t LIMIT 1") == [(7,)]

    # 二つのファイルのどちらかを確定できなければ、どちらも書き換えない。
    other = folder / "lock2.db"
    aux = native(other)
    aux.execute("CREATE TABLE u(x)")
    aux.execute("INSERT INTO u VALUES('old')")
    assert blood.run("ATTACH ? AS o", str(other)) == []
    for end in ["ROLLBACK", "COMMIT"]:
        for sql in ["BEGIN", "UPDATE t SET x = x + 100", "UPDATE o.u SET x = 'new'"]:
            assert blood.run(sql) == []
        aux.execute("BEGIN IMMEDIATE")
        assert blood.run("COMMIT") == ("error", 5, "database is locked")
        assert con.execute("SELECT x FROM t").fetchall() == [(1,), (2,), (3,), (6,)], "片方だけ確定しています"
        aux.execute("COMMIT")
        assert blood.run(end) == []
        # 取り消した変更が、後の書き込みに紛れ込まない。
        assert blood.run("CREATE TABLE IF NOT EXISTS o.later(x)") == []
        done = end == "COMMIT"
        assert blood.run("SELECT x FROM o.u") == aux.execute("SELECT x FROM u").fetchall() == [("new" if done else "old",)]
        assert blood.run("SELECT x FROM t") == con.execute("SELECT x FROM t").fetchall() == [(x + 100 * done,) for x in (1, 2, 3, 6)]
    aux.close()
    blood.close()
    con.close()


def recovery(binary, folder):
    """本家が書き込みの途中で止まった状態を写し取り、Blood 版に復旧させる。"""
    path, crashed = folder / "crash.db", folder / "crashed.db"
    con = native(path)
    con.execute("CREATE TABLE t(id INTEGER PRIMARY KEY, x)")
    con.execute("WITH RECURSIVE c(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM c WHERE i<3000) INSERT INTO t SELECT i, 'old ' || i FROM c")
    before = con.execute("SELECT * FROM t").fetchall()
    con.execute("PRAGMA cache_size=5")
    con.execute("BEGIN")
    con.execute("UPDATE t SET x = 'new value ' || id || hex(zeroblob(20))")
    shutil.copy(path, crashed)
    shutil.copy(f"{path}-journal", f"{crashed}-journal")
    con.execute("ROLLBACK")
    con.close()
    assert crashed.read_bytes() != path.read_bytes(), "書き込みの途中になっていません"
    blood = Blood(binary, crashed)
    assert blood.run("SELECT * FROM t") == before, "ジャーナルから戻せていません"
    assert not pathlib.Path(f"{crashed}-journal").exists()
    assert blood.run("INSERT INTO t VALUES(9999, 'after')") == []
    blood.close()
    con = native(crashed)
    assert con.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    con.close()
    parent_journals(binary, folder)


def parent_journals(binary, folder):
    """複数ファイルのコミットの途中で止まった状態。親ジャーナルが残っていれば戻し、もう無ければ確定する。"""
    source = folder / "parent.db"
    con = native(source)
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES('old')")
    con.execute("BEGIN")
    con.execute("UPDATE t SET x = 'new'")
    con.execute("PRAGMA cache_size=1")
    con.execute("CREATE TABLE fill AS WITH RECURSIVE c(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM c WHERE i<4000) SELECT i, hex(zeroblob(50)) FROM c")
    journal = bytearray(pathlib.Path(f"{source}-journal").read_bytes())
    con.execute("COMMIT")
    con.close()
    # 同期する前のジャーナルは件数が 0 なので、1 ページ目からの件数を入れる。
    size = struct.unpack(">I", journal[24:28])[0]
    struct.pack_into(">I", journal, 8, (len(journal) - 512) // (size + 8))
    seen = set()
    for name in ["a.db-mj0123AB9CD", "日本語-mj0123AB9CD", "a.db-other"]:
        for exists in [False, True]:
            for signed in [False, True]:
                for error in [0, 1]:
                    parent = folder / name
                    text = str(parent).encode()
                    told = sum(c - 256 if signed and c > 127 else c for c in text) + error
                    tail = struct.pack(">I", 0x40000000 // size + 1) + text + struct.pack(">II", len(text), told & 0xFFFFFFFF) + bytes(journal[:8])
                    if exists:
                        parent.write_bytes(b"x")
                    got = []
                    for who in ["blood", "native"]:
                        path = folder / f"parent-{who}.db"
                        shutil.copy(source, path)
                        pathlib.Path(f"{path}-journal").write_bytes(bytes(journal) + tail)
                        db = Blood(binary, path) if who == "blood" else native(path)
                        got.append(db.run("SELECT x FROM t") if who == "blood" else native_run(db, "SELECT x FROM t"))
                        db.close()
                        assert not pathlib.Path(f"{path}-journal").exists()
                    parent.unlink(missing_ok=True)
                    assert got[0] == got[1], (name, exists, signed, error, got)
                    seen.add(got[0][0][0])
    assert seen == {"old", "new"}, seen


def refusals(binary, folder):
    """読めないファイルは、壊さずにエラーで断る。"""
    header = b"SQLite format 3\0" + b"\x10\x00\x01\x01\x00@  "
    for name, data, code in [
        ("text", b"not a database " * 50, 26),
        ("short", b"SQLite format 3\0", 26),
        ("empty-page", header + bytes(4096 - len(header)), 11),
    ]:
        path = folder / name
        path.write_bytes(data)
        blood = Blood(binary, path)
        assert blood.opened.get("code") == code, (name, blood.opened)
        blood.close()
        assert path.read_bytes() == data, name

    path = folder / "wal.db"
    con = native(path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE t(x)")
    blood = Blood(binary, path)
    assert "write-ahead log" in blood.opened["error"], blood.opened
    blood.close()
    con.close()  # 最後の接続が閉じると WAL は本体へ書き戻される。
    blood = Blood(binary, path)
    assert blood.run("SELECT * FROM t") == []
    assert blood.run("INSERT INTO t VALUES(1)") == ("error", 8, "unsupported: WAL database is read-only")
    # 開いた後にログへ書かれたら、古い内容を返さずに断る。
    con = native(path)
    con.execute("INSERT INTO t VALUES(2)")
    assert "write-ahead log" in blood.run("SELECT * FROM t")[2]
    con.close()
    assert blood.run("SELECT * FROM t") == [(2,)]
    blood.close()

    malformed(binary, folder)

    path = folder / "auto.db"
    con = native(path)
    con.execute("PRAGMA auto_vacuum=FULL")
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES(1)")
    con.close()
    blood = Blood(binary, path)
    assert blood.run("SELECT * FROM t") == [(1,)]
    assert blood.run("DELETE FROM t") == ("error", 8, "unsupported: auto_vacuum database is read-only")
    assert blood.run("SELECT * FROM t") == [(1,)]
    blood.close()

    # 1 バイトずつ壊しても、エラーになるだけで異常終了しない。
    path = folder / "good.db"
    con = native(path)
    con.executescript("PRAGMA page_size=512;" + ";".join(SCHEMA))
    con.execute("WITH RECURSIVE c(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM c WHERE i<60) INSERT INTO t SELECT i, i, 's' || i, zeroblob(i * 20) FROM c")
    con.execute("DELETE FROM t WHERE id % 3 = 0")
    con.close()
    good = path.read_bytes()
    rng = random.Random(7)
    broken = folder / "broken.db"
    for _ in range(150):
        data = bytearray(good)
        for _ in range(rng.randrange(1, 4)):
            data[rng.randrange(len(data))] = rng.choice([0, 1, 127, 128, 255, rng.randrange(256)])
        broken.write_bytes(data)
        blood = Blood(binary, broken)
        for sql in ["SELECT * FROM t", "PRAGMA integrity_check", "INSERT INTO t VALUES(1000, 1, 'z', x'00')", "DELETE FROM t WHERE id > 20", "VACUUM"]:
            blood.run(sql)
        blood.close()


def malformed(binary, folder):
    """本家の integrity_check が見つける壊れ方を、開くときに断る。"""
    path = folder / "whole.db"
    con = native(path)
    for sql in [
        "PRAGMA page_size=512",
        "CREATE TABLE t(id INTEGER PRIMARY KEY, x TEXT)",
        "CREATE INDEX tx ON t(x)",
        "INSERT INTO t VALUES(1, 'needle'), (2, hex(zeroblob(1500)))",
        "CREATE TABLE gone AS SELECT zeroblob(9000) AS x",
        "DROP TABLE gone",
    ]:
        con.execute(sql)
    con.close()
    good = path.read_bytes()
    pages = [good[i:i + 512] for i in range(0, len(good), 512)]
    free = struct.unpack(">I", good[36:40])[0]
    # 表の葉にある長い行から、あふれページをたどって最後のページを探す。
    chains = [i for i, p in enumerate(pages) if 0 < struct.unpack(">I", p[:4])[0] <= len(pages) and set(p[8:]) == {ord("0")}]
    last = struct.unpack(">I", pages[chains[-1]][:4])[0] - 1
    while following := struct.unpack(">I", pages[last][:4])[0]:
        last = following - 1
    at = good.index(b"\x03\x19\x01needle") if b"\x03\x19\x01needle" in good else good.index(b"\x03\x19\x09needle")
    cases = {
        "未使用ページの数": (36, struct.pack(">I", free - 1)),
        "未使用ページの数が 0": (36, struct.pack(">I", 0)),
        "あふれページの終わり": (last * 512, struct.pack(">I", 2)),
        "索引の文字列の長さ": (at + 1, b"\x7f"),
        "索引のヘッダーの長さ": (at, b"\x7f"),
    }
    for name, (offset, data) in cases.items():
        broken = folder / "malformed.db"
        broken.write_bytes(good[:offset] + data + good[offset + len(data):])
        con = native(broken)
        try:
            found = con.execute("PRAGMA integrity_check").fetchall()
        except sqlite3.DatabaseError as e:
            found = str(e)
        con.close()
        assert found != [("ok",)], (name, "本家が壊れていないと言っています")
        blood = Blood(binary, broken)
        assert blood.opened.get("code") == 11, (name, blood.opened, found)
        blood.close()
    blood = Blood(binary, path)
    assert blood.run("SELECT id FROM t WHERE x = 'needle'") == [(1,)]
    blood.close()


def bulk(binary, folder):
    """まとめて組み立てた木を本家に読ませる。ページの大きさ、あふれる行、深い木、取り消しを組み合わせる。"""
    checked = 0
    for size in [512, 1024, 4096, 65536]:
        for rows, text in [(1, "'x'"), (600, "'k'||i"), (9000, "'k'||(i*7919%9000)"), (3000, "substr(printf('%0*d', CASE WHEN i%40=0 THEN 9000 ELSE i%300 END, i), 1)")]:
            one, two = folder / f"bulk-{size}-{rows}.db", folder / f"bulk-{size}-{rows}-native.db"
            for path in (one, two):
                path.unlink(missing_ok=True)
            blood, native = Blood(binary, one), sqlite3.connect(two, isolation_level=None)
            fill = f"WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<{rows}) INSERT INTO t SELECT {{0}}, {text}, ({{0}})*0.5, CASE WHEN i%7 THEN i*31%1000 END FROM n"
            for step, sql in enumerate([
                f"PRAGMA page_size={size}",
                "CREATE TABLE t(id INTEGER PRIMARY KEY, s TEXT, r REAL, n INT)",
                "CREATE INDEX early ON t(n, r DESC)",
                fill.format("i"),
                "CREATE INDEX late ON t(s)",
                "CREATE UNIQUE INDEX one ON t(r DESC, s)",
                "BEGIN",
                "UPDATE t SET n = n + 1, s = s || 'z' WHERE id % 3 = 0",
                "SAVEPOINT p",
                "DELETE FROM t WHERE id % 2 = 0",
                "ROLLBACK TO p",
                "COMMIT",
                "BEGIN",
                "UPDATE t SET s = 'gone'",
                "ROLLBACK",
                "DELETE FROM t WHERE n BETWEEN 100 AND 400",
                fill.format(f"i + {rows}"),
            ]):
                got = blood.run(sql)
                native.execute(sql).fetchall()
                if isinstance(got, tuple):
                    raise SystemExit(f"{size} バイトのページ、{rows} 行: {sql}\n{got}")
                # 索引がそろった後は、書いたファイルをそのつど本家で開いて調べる。
                if step > 3 and not native.in_transaction:
                    other = sqlite3.connect(one)
                    if other.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or other.execute("PRAGMA page_size").fetchone() != (size,):
                        raise SystemExit(f"{size} バイトのページ、{rows} 行: {sql} の後のファイルが壊れています")
                    for ask in ["SELECT * FROM t", "SELECT n, r FROM t INDEXED BY early ORDER BY n, r DESC", "SELECT s FROM t INDEXED BY late ORDER BY s"]:
                        if other.execute(ask).fetchall() != native.execute(ask).fetchall():
                            raise SystemExit(f"{size} バイトのページ、{rows} 行: {sql} の後の {ask} が違います")
                    other.close()
                    checked += 1
            # 本家が続きを書き、Blood 版が読む。
            other = sqlite3.connect(one, isolation_level=None)
            for db in (other, native):
                db.execute("DELETE FROM t WHERE id % 5 = 1")
                db.execute("INSERT INTO t(s, r, n) VALUES('end', -1, 5)")
            other.close()
            if blood.run("SELECT * FROM t") != native.execute("SELECT * FROM t").fetchall() or blood.run("PRAGMA integrity_check") != [("ok",)]:
                raise SystemExit(f"{size} バイトのページ、{rows} 行: 本家が書いた続きを正しく読めません")
            blood.close()
            native.close()
            checked += 1
    print(f"まとめて書いた木: {checked} 回の確認で一致")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bin", help="作成済みの実行ファイル")
    ap.add_argument("--batch", help="一括実行を試みる行数の下限 (0 なら必ず試みる)")
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--steps", type=int, default=250, help="1 つの乱数列で加える変更の数")
    args = ap.parse_args()
    Blood.batch = args.batch
    binary = args.bin or str(ROOT / "dist/sqlite")
    if not args.bin:
        subprocess.run(["blood", "build", "--release", "playground.sqlite.main", "-o", binary], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    start = time.time()
    with tempfile.TemporaryDirectory(prefix="blood-sqlite-") as tmp:
        folder = pathlib.Path(tmp)
        for name, check in [("ロック", locking), ("ジャーナルからの復旧", recovery), ("読めないファイル", refusals)]:
            check(binary, folder)
            print(f"{name}: 一致")
        bulk(binary, folder)
        total = sum(exchange(binary, folder, seed, args.steps) for seed in range(args.seeds))
        print(f"ファイルの交換: {args.seeds} 通り、{total} 件の変更で一致 ({time.time() - start:.1f} 秒)")


if __name__ == "__main__":
    sys.exit(main())
