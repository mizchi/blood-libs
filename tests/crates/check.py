"""crates/ の移植を、同じ入力を与えた本物の crate の出力と突き合わせる。

    python3 tests/crates/check.py            全部
    python3 tests/crates/check.py heck strsim  名前が一致する操作だけ
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import random
import re
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / ".blood/oracle"
rng = random.Random(20261224)


def nums(most, top=9):
    return [rng.randrange(top) for _ in range(rng.randrange(most + 1))]


def string(alphabet, most):
    return "".join(rng.choice(alphabet) for _ in range(rng.randrange(most + 1)))


def itertools():
    for _ in range(120):
        for op, most in (("combinations", 7), ("multisets", 5), ("permutations", 5)):
            yield {"op": "itertools." + op, "xs": nums(most), "n": rng.randrange(5)}
        yield {"op": "itertools.powerset", "xs": nums(7)}
        yield {"op": "itertools.product", "xs": nums(9), "n": rng.randrange(1, 5)}
        for op in ("windows", "kmerge"):
            yield {"op": "itertools." + op, "xs": nums(20), "n": rng.randrange(1, 7)}
        for op in ("interleave", "zip_longest"):
            yield {"op": "itertools." + op, "xs": nums(9), "ys": nums(9)}
        for op in ("chunk_by", "unique", "unique_by", "duplicates", "intersperse", "counts", "minmax"):
            yield {"op": "itertools." + op, "xs": nums(16)}
        yield {"op": "itertools.all_equal", "xs": nums(4, 2)}


def shlex():
    # 語頭の「\\改行」だけは Rust 版と違う(CRATES.md)ので、改行の直前に \\ を置かない。
    for _ in range(4000):
        s = string("ab \t\n'\"\\#$`!^~*日", 14)
        yield {"op": "shlex.split", "a": re.sub(r"\\+\n", "\n", s)}
        yield {"op": "shlex.quote", "a": string("ab-_./ \n'\"\\#$`!^~*{}=日\0" if rng.random() < .1 else "ab-_./ \n'\"\\#$`!^~*{}=日", 9)}


def heck():
    for _ in range(4000):
        yield {"op": "heck", "a": string("abcXYZ019_- .ßŉfiΣσςİıÀéДжǅǆ日本ﬀΐ\u0301", 14)}
    for s in ("XMLHttpRequest", "aΣ", "ΑΣ ΒΣ", "FIELD_NAME11", "99BOTTLES", "abc123DEF456", "ABC123dEEf456"):
        yield {"op": "heck", "a": s}


def strsim():
    for _ in range(4000):
        alphabet = rng.choice(("ab", "abcd", "abcdefgh", "あいう漢a"))
        a = string(alphabet, 12)
        b = string(alphabet, 12)
        if rng.random() < .5:  # 近い文字列どうしも必要
            b = list(a)
            for _ in range(rng.randrange(4)):
                b.insert(rng.randrange(len(b) + 1), rng.choice(alphabet))
                b.pop(rng.randrange(len(b)))
            b = "".join(b)
        yield {"op": "strsim", "a": a, "b": b}
        if a.isascii():  # 非 ASCII の分母は Rust 版だけバイト数
            yield {"op": "strsim.dice", "a": a.replace("d", " "), "b": b.replace("d", " ")}


def scalars():
    """全部の文字を 128 個ずつ。"""
    for at in range(0, 0x110000, 128):
        if not 0xD800 <= at < 0xE000:
            yield "".join(map(chr, range(at, at + 128)))


def normalization():
    for s in scalars():
        yield {"op": "normalization", "a": s}
        yield {"op": "normalization", "a": "".join(unicodedata.normalize("NFD", c) for c in s)}
    marks = [chr(c) for c in range(0x300, 0x370)] + list("\u3099\u309a\u093c\u0f71\u0f72\u0f74\u0dca\u1133e")
    jamo = [chr(c) for c in (*range(0x1100, 0x1114), *range(0x1160, 0x1177), *range(0x11A6, 0x11C4), 0xAC00, 0xAC01, 0xD7A3)]
    for _ in range(4000):
        yield {"op": "normalization", "a": string(list("aeouAか\u1e9b\u0344\u1fee①") + marks * 1, 40)}
        yield {"op": "normalization", "a": string(jamo + marks[:3] + ["a"], 20)}


def segmentation():
    # 各種別の代表。種別が隣り合う全ての組と、長めのランダム列。
    kinds = list("a漢あカ1_:;.,'\" !?)\u2029\r\n\t\u0301\u200d\u00adא🇯👩Ⓜ©A$") + ["\u3000", "\u0085", "\u2019", "ª", "。", "「"]
    for a in kinds:
        for b in kinds:
            for c in kinds:
                yield {"op": "segmentation", "a": a + b + c}
    for _ in range(12000):
        yield {"op": "segmentation", "a": string(kinds, 24)}
        yield {"op": "segmentation", "a": string("aAb1.,' \u0301\u200dא\"", 16)}
    for s in scalars():
        yield {"op": "segmentation", "a": s}
        yield {"op": "segmentation", "a": "a".join(s)}
        yield {"op": "segmentation", "a": "a. ".join(s)}


SUITES = [itertools, shlex, heck, strsim, normalization, segmentation]


def rust():
    subprocess.run(["cargo", "build", "--release", "--locked", "--quiet"], cwd=HERE, check=True,
                   env={**os.environ, "CARGO_TARGET_DIR": str(OUT)})
    return OUT / "release/oracle"


def blood():
    exe = OUT / "blood"
    subprocess.run(["blood", "build", "playground.crates.oracle.main", "--release", "-o", exe],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    return exe


def parsed(line):
    # 制御文字のエスケープの書き方は JSON の書き手ごとに違うので、値として比べる。
    try:
        return json.loads(line)
    except ValueError:
        return line


def main(only):
    OUT.mkdir(parents=True, exist_ok=True)
    cases = [c for suite in SUITES for c in suite() if not only or c["op"].split(".")[0] in only]
    path = OUT / "cases.jsonl"
    path.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases))
    with ThreadPoolExecutor() as pool:
        exes = [f.result() for f in (pool.submit(rust), pool.submit(blood))]
        want, got = pool.map(lambda exe: subprocess.check_output([exe, path]).decode().split("\n"), exes)
    if len(want) != len(cases) + 1 or len(got) != len(want):
        raise SystemExit(f"line counts differ: {len(cases)} cases, rust {len(want)}, blood {len(got)}")
    bad = [(c, w, g) for c, w, g in zip(cases, want, got) if w != g and parsed(w) != parsed(g)]
    for c, w, g in bad[:10]:
        print(json.dumps(c, ensure_ascii=False), "rust :  " + w, "blood:  " + g, sep="\n", file=sys.stderr)
    failed = Counter(c["op"] for c, _, _ in bad)
    for op, n in Counter(c["op"] for c in cases).items():
        print(f"{op}: {n - failed[op]}/{n}")
    if bad:
        raise SystemExit(f"{len(bad)} of {len(cases)} cases differ")


main(set(sys.argv[1:]))
