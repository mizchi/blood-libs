"""pkgs/ にある crate の移植を、同じ入力を与えた本物の crate の出力と突き合わせる。

    python3 tests/crates/check.py            全部
    python3 tests/crates/check.py heck strsim  選んだものだけ
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import bz2
import hashlib
import json
import math
import os
import re
import struct
import subprocess
import sys
import unicodedata

from cases import nums, rng, string
import suites

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "dist/crates/oracle"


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
        for op in ("chunk_by", "unique", "unique_by", "duplicates", "intersperse", "run_lengths", "counts", "partition", "minmax"):
            yield {"op": "itertools." + op, "xs": nums(16)}
        yield {"op": "itertools.all_equal", "xs": nums(4, 2)}


def shlex():
    # 語頭の「\\改行」だけは Rust 版と違う(CRATES.md)ので、改行の直前に \\ を置かない。
    for _ in range(4000):
        s = string("ab \t\n'\"\\#$`!^~*日", 14)
        yield {"op": "shlex.split", "a": re.sub(r"\\+\n", "\n", s)}
        yield {"op": "shlex.join", "a": string("ab \"'$日", 6), "b": string("ab-_./\n\\!", 6)}
        yield {"op": "shlex.quote", "a": string("ab-_./ \n'\"\\#$`!^~*{}=日\0" if rng.random() < .1 else "ab-_./ \n'\"\\#$`!^~*{}=日", 9)}


def smallvec():
    for _ in range(3000):
        yield {"op": "smallvec", "xs": [x for _ in range(rng.randrange(1, 14)) for x in (rng.choice((0, 0, 0, 1, 2, 2, 3, 4, 5, 6)), rng.randrange(8), rng.randrange(50))], "ys": nums(5)}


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


def crc():
    names = re.findall(r'"(CRC-.*?)" =>', (ROOT / "pkgs/crc/crc_data.blood").read_text())
    assert len(names) == 112
    for name in names:
        for data in (b"", b"123456789", rng.randbytes(1), rng.randbytes(300)):
            yield {"op": "crc", "a": name, "xs": [*data]}


def bs58():
    digits = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    for n in range(1500):
        data = bytes(rng.randrange(4)) + rng.randbytes(n % 70)
        yield {"op": "bs58", "xs": [*data]}
        yield {"op": "bs58.decode", "a": string(digits, 60) + ("0" if n % 50 == 0 else "")}
        full = data + hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
        if n % 7 == 0:
            full = full[:-1]
        x, text = int.from_bytes(full), ""
        while x:
            x, d = divmod(x, 58)
            text = digits[d] + text
        yield {"op": "bs58.decode_check", "a": "1" * (len(full) - len(full.lstrip(b"\0"))) + text}


def cobs():
    for n in range(1200):
        data = [rng.choice((0, 1, 7, 255)) if n % 2 else rng.randrange(1, 256) for _ in range(rng.choice((n % 20, n)))]
        yield {"op": "cobs", "xs": data}
        yield {"op": "cobs.decode", "xs": [min(x, 5) for x in data[:12]]}


def bzip2():
    words = [string("abcdefgh ", 9).encode() for _ in range(40)]
    for n in range(1500):
        size = rng.choice((n % 30, n, 3 * n))
        data = b"".join((bytes([rng.randrange(4)]) * rng.choice((1, 1, 2, 3, 4, 5, 254, 255, 256, 260, 300)) for _ in range(size // 20)) if n % 3 == 0
                        else (rng.choice(words) for _ in range(size // 4)) if n % 3 == 1
                        else (bytes([rng.randrange(256)]) for _ in range(size)))
        if n % 10 == 0:
            data = data[:20] * rng.randrange(1, 40)
        yield {"op": "bzip2", "xs": [*data], "n": n % 9 + 1}
        packed = bytearray(bz2.compress(data[:300], n % 9 + 1))
        for _ in range(n % 4):
            at = rng.randrange(len(packed))
            match rng.randrange(4):
                case 0: del packed[at:]
                case 1: packed[at:at] = packed[:at]
                # packed[14] の最上位ビットは、古い版の「かき混ぜたブロック」の印。こちらは対応しない。
                case _: packed[at] ^= 1 << rng.randrange(7 if at == 14 else 8)
            if not packed:
                break
        if n % 5 == 0:
            packed += bz2.compress(data[:50])
        if packed:  # 空の入力を、Rust 版は空の出力にする
            yield {"op": "bzip2.decode", "xs": [*packed]}
    for level, kinds, size in ((1, 200, 350_000), (1, 2, 300_000), (2, 5, 500_000), (9, 100, 1_900_000), (5, 1, 40_000_000 // 8)):
        yield {"op": "bzip2.big", "xs": [rng.getrandbits(63), kinds, size], "n": level}


def lzw():
    for n in range(1200):
        size = rng.randrange(2, 9)
        flags = size * 4 + n % 4
        most = rng.choice((n % 40, n, 9000 if n % 40 == 0 else 99))
        # weezl は 1 つの項目に付く 17 個目の子を登録し損ねて長くなるので、文字は 16 種までにする。
        symbols = rng.sample(range(1 << size), rng.choice((2, min(16, 1 << size))))
        yield {"op": "lzw", "xs": rng.choices(symbols, k=most), "n": flags}
        # 読む側には、書く側が出さない並びも与える。
        yield {"op": "lzw.decode", "xs": [rng.randrange(rng.choice((4, 256))) for _ in range(rng.randrange(40))], "n": flags}
        yield {"op": "lzw.decode", "xs": [*lzw_codes(size, n % 4)], "n": flags}


def lzw_codes(size, flags):
    """表の範囲にだいたい収まる符号の列。約 4100 語まで続け、表が埋まった後も通す。"""
    clear, held, count, out = 1 << size, 0, 0, bytearray()
    width, entries, fresh = size + 1, clear + 2, True
    for left in reversed(range(rng.choice((5, 60, 4500 if rng.random() < .1 else 200)))):
        code = clear + 1 if left == 0 else clear if rng.random() < .002 else rng.randrange(clear) if fresh else rng.randrange(min(entries + 1, 4096))
        while not fresh and left and code == clear + 1:
            code = rng.randrange(clear)
        held = held << width | code if flags & 1 == 0 else held | code << count
        count += width
        if code == clear:
            width, entries, fresh = size + 1, clear + 2, True
        elif fresh:
            fresh = False
        elif entries < 4096:
            entries += 1
            width += entries + (flags >> 1) >= 1 << width and width < 12
    pad = -count % 8
    return (held << pad if flags & 1 == 0 else held).to_bytes((count + pad) // 8, "big" if flags & 1 == 0 else "little")


def ucd():
    for s in scalars():
        yield {"op": "ucd", "a": s}


def stringprep():
    ops = ("sasl", "name", "node", "resource", "x520")
    letters = "aZß1 @/\u00aa\u00a0\u00ad\u0301\u0627\u05d0\u0661\u0221\u2168\ufb01\u0130\u3000"
    for c in range(0x110000):
        if not 0xD800 <= c < 0xE000 and (c < 0x3400 or c % 97 == 0 or 0xF900 <= c < 0x10000 or 0x1D400 <= c < 0x1D800):
            yield {"op": "stringprep." + ops[c % 5], "a": chr(c) + rng.choice(("", "a", "\u05d0")), "n": rng.randrange(2)}
    for op in ops:
        for _ in range(2000):
            yield {"op": "stringprep." + op, "a": string(letters, 5), "n": rng.randrange(2)}


def truncate():
    for _ in range(4000):
        s = string("abc 日本e\u0301", rng.choice((8, 40)))
        n = rng.randrange(20)
        # 先頭の半角 1 文字だけを落とせば済むのに末尾が全角だと、Rust 版の中央寄せは panic する。
        if not (s.rstrip("\u0301")[-1:] in set("日本") and s[0] not in "日本" and sum(1 + (c in "日本") - (c == "\u0301") for c in s) == n + 1):
            yield {"op": "truncate", "a": s, "n": n}


def rng_():
    for n in range(300):
        yield {"op": "rng", "n": n if n < 9 else rng.getrandbits(63)}
        yield {"op": "rng.new", "xs": [rng.getrandbits(64) for _ in range(4)]}


def distr():
    pair = lambda: [rng.choice((.3, 1, 2, rng.uniform(.05, 9))), rng.choice((.5, 1, rng.uniform(.05, 9)))]
    params = {
        "standard_normal": lambda: [], "standard_exponential": lambda: [], "exponential": pair, "chi_squared": pair, "student_t": pair,
        "poisson": lambda: [rng.choice((.1, 3, 11.9, 12, 13, 40, rng.uniform(12, 1e4), 1e15))],
        "binomial": lambda: [rng.choice((1, 20, 1000, 10**6, 10**15)), rng.choice((0, 1, .5, 1e-17, .001, rng.random(), rng.random()))],
        "geometric": lambda: [rng.choice((1, .7, .5, .01, 1e-9, rng.uniform(1e-6, 1)))],
        "zipf": lambda: [rng.choice((1, 2, 100, 10**9)), rng.choice((0, .5, 1, 1.5, rng.uniform(0, 5)))],
        "zeta": lambda: [rng.choice((1.1, 2, rng.uniform(1.05, 6)))],
        "on_circle": lambda: [], "in_disc": lambda: [], "on_sphere": lambda: [], "in_ball": lambda: [],
    }
    for n in range(40):
        yield {"op": "distr.weighted", "n": n, "fs": [rng.choice((0, 1, 1, rng.uniform(0, 9))) for _ in range(rng.randrange(1, 9))] + [2.5]}
    names = "normal log_normal gamma fisher_f beta pert triangular cauchy gumbel frechet weibull pareto inverse_gaussian skew_normal"
    for name in [*params, *names.split()]:
        for _ in range(250):
            xs = params.get(name, lambda: pair() + [rng.choice((0, 1, 2, 4, rng.uniform(.1, 5)))])()
            if name == "frechet" and not xs[2]:
                xs[2] = 1
            yield {"op": "distr", "a": name, "xs": [bits(float(x)) for x in xs], "n": rng.getrandbits(60)}


def seahash():
    for n in [*range(70)] * 5 + [1000, 4096]:
        yield {"op": "seahash", "xs": [*rng.randbytes(n)], "n": rng.getrandbits(60)}


def approx():
    edge = (0.0, -0.0, 1.0, -1.0, 5e-324, -5e-324, 1e-17, 1.7976931348623157e308, math.inf, -math.inf, math.nan)
    for _ in range(3000):
        a = rng.choice(edge) if rng.random() < .3 else rng.uniform(-3, 3)
        b = rng.choice((rng.choice(edge), a, -a, a + rng.choice((1e-16, 1e-15, 1e-7, 1e-3)), a * (1 + 2.0 ** -rng.randrange(20, 54))))
        if a * b <= 0 and abs(a) + abs(b) < 1e-300:
            # 0 をまたぐ非正規化数を、Rust 版は符号が違うというだけで遠いとする。
            continue
        yield {"op": "approx", "xs": [*map(bits, (a, b, rng.choice((0.0, 1e-15, 1e-7, .001))))], "n": rng.choice((0, 1, 2, 5, 1000))}


def js_number():
    xs = [0.0, -0.0, math.inf, -math.inf, math.nan, 1e21, 999999999999999900000, 1e-6, 1e-7, 9.5e-7, 5e-324, 1.7976931348623157e308, .5, 1.5, 2.5, -.5, 1.005, 1.45, 123.456, 1e20, 100.0]
    for _ in range(6000):
        x = rng.choice((rng.uniform(-1e3, 1e3), rng.randrange(10**6) / 8, round(rng.random(), rng.randrange(1, 9)), rng.random() * 10.0 ** rng.randrange(-20, 25), *struct.unpack("<d", rng.randbytes(8))))
        xs.append(x)
    for x in xs:
        yield {"op": "js_number", "xs": [bits(x)], "n": rng.choice((0, 1, 2, 3, 10, 20, 100))}


def color_quant():
    for n in range(60):
        size = rng.choice((1, 7, 499, 1500, 4000))
        few = [[*rng.randbytes(3), rng.choice((0, 128, 255))] for _ in range(rng.choice((2, 30, 3000)))]
        yield {"op": "color_quant", "xs": sum((rng.choice(few) for _ in range(size)), []), "n": rng.choice((8, 16, 64, 200, 256)), "ys": [rng.choice((1, 3, 10))]}


def ddsketch():
    for _ in range(600):
        spread = rng.choice((1, 3, 30))
        xs = [bits(rng.choice((1, 1, 1, -1, 0)) * math.exp(rng.gauss(0, spread))) for _ in range(rng.choice((0, 1, 10, 300)))]
        yield {"op": "ddsketch", "xs": xs, "n": rng.randrange(len(xs) + 1), "ys": [bits(rng.choice((.01, .05, .001))), rng.choice((128, 256, 2048))]}
        yield {"op": "ddsketch.encode", "xs": xs[:40], "n": rng.choice((1, 2, 1000, 2**40 + 1))}
    store = lambda kind: bytes([1 << 2 | kind, 2, rng.randrange(128), 2 << 1, rng.randrange(128), 4])
    each = lambda kind: bytes([2 << 2 | kind, 3, *(rng.randrange(128) for _ in range(3))])
    dense = lambda kind: bytes([3 << 2 | kind, 3, rng.randrange(128), rng.randrange(8), 2, 4, 6])
    for _ in range(2000):
        data = b"\x02" + struct.pack("<dd", 1.02, 0) + b"".join(rng.choice((store, each, dense))(rng.choice((1, 3))) for _ in range(rng.randrange(4)))
        if rng.random() < .3:
            data = data[:rng.randrange(len(data) + 1)]
        yield {"op": "ddsketch.decode", "xs": [*data]}


def ndarray_():
    for _ in range(3000):
        shape = [rng.choice((1, 2, 3, 4)) for _ in range(rng.randrange(1, 5))]
        if rng.random() < .05:
            shape[-1] = 0
        axes, ops = len(shape), []
        zero = 0 in shape
        for _ in range(rng.randrange(6)):
            op = rng.randrange(6)
            # 空の軸からは選べないので、軸の数が分からなくなる。
            if op == 1 and (axes == 1 or zero) or op == 4 and axes == 5:
                continue
            ops += [op, rng.randrange(axes + (op == 4)), rng.randrange(5 if op else 2)]
            zero = zero or op == 0
            axes += {1: -1, 4: 1}.get(op, 0)
        yield {"op": "ndarray", "xs": shape, "ys": ops, "n": rng.randrange(9)}


def email():
    words = ["a", "b.c", "joe", "José", "用户", ".", "@", "@", "@", "\"", "\\", " ", "<", ">", " <", "example.com", "Example.COM", "-", "[127.0.0.1]", "[", "]", "+tag",
             "x" * 60, "..", "!#$%&'*/=?^_`{|}~", "(", ",", "\t", "\x7f", "é.jp", "\"a@b\"", "\\\""]
    for _ in range(12000):
        s = "".join(rng.choices(words, k=rng.randrange(8)))
        if len(s) < 60 or s[0] != "<":  # 誤りが 2 つあるとき、どちらを先に言うかが違う
            yield {"op": "email", "b": s}
        local, host = (".".join(rng.choices(["a", "José", "x+y", "用户", "-", "Q9"], k=rng.randrange(1, 4))) for _ in range(2))
        yield {"op": "email", "b": rng.choice(("%s@%s", "Joe <%s@%s>", '"J. <Q> \\" x" <%s@%s> ', "<%s@%s>", "%s@[%s]", '"%s"@%s')) % (local, host.replace("x+y", "x-y"))}


def unit_prefix():
    for _ in range(4000):
        yield {"op": "unit_prefix", "xs": [bits(rng.choice((-1, 1)) * rng.choice((rng.random() * 10 ** rng.randrange(-5, 32), 1000.0 ** rng.randrange(10), 1024.0 ** rng.randrange(10), 0.0, math.inf)))]}


def half():
    for at in range(0, 65536, 256):
        yield {"op": "half.widen", "xs": [*range(at, at + 256)]}
    for _ in range(3000):
        # 半精度の範囲とその境目、丸めの同点を多めに引く。Rust 版は f64 の下位 32 ビットを
        # 捨ててから丸めるので、同点からのずれはそれより上で作る。
        x = rng.getrandbits(64)
        e = rng.choice((0, rng.randrange(990, 1050), rng.randrange(870, 905), rng.randrange(2048)))
        x = x & ~(0x7FF << 52) | e << 52
        yield {"op": "half.narrow", "xs": [x >> 32 << 32, x >> 41 << 41, (x >> 42 << 42) + (1 << 32), x >> 60 << 60 | 0x47EFFE0 << 32, x >> 45 << 45]}


def humantime():
    units = "ns us µs ms s sec secs m min mins hour hr h days d wk w months M y yrs parsec q".split()
    for n in range(4000):
        text = "".join(str(rng.randrange(1, 30)) + rng.choice(("", "", ".5", ".125", ".0", ".")) + rng.choice(("", " "))
                       + rng.choice(units) + rng.choice(("", " ", "  ")) for _ in range(rng.randrange(1, 4)))
        if n % 3 == 0:
            text = string("0123.. msdhy-", 8)
        # 数字が続かない小数点では、Rust 版の報告する位置が次の文字に左右される。小数の付いた ns は .0 でも拒まれる。
        text = re.sub(r"\.[ .-]+", ".", text).replace(".0ns", "ns").replace(".0 ns", "ns")
        yield {"op": "humantime.parse", "a": text}
        yield {"op": "humantime.format", "n": rng.getrandbits(rng.randrange(1, 64))}


def encoding():
    source = (ROOT / "pkgs/encoding/encoding_data.blood").read_text()
    labels = [re.findall(r'"(.*?)"', line) for line in source.splitlines() if "=> .Some(" in line]
    assert len(labels) == 40
    for names in labels:
        for name in names:
            yield {"op": "encoding.decode", "a": f" {name.upper()}\t", "xs": [0x41, 0xB1, 0xE9]}
        name = names[0]
        # 全ての 2 バイト(1 バイト系では全ての 1 バイト)と、ASCII を挟んだ壊れた列。
        for lead in range(256):
            yield {"op": "encoding.decode", "a": name, "xs": [x for trail in range(256) for x in (lead, trail)]}
            yield {"op": "encoding.decode", "a": name, "xs": [x for trail in range(256) for x in (lead, trail, 0x22)]}
            if "euc-jp" in names or "iso-2022-jp" in names:
                yield {"op": "encoding.decode", "a": name, "xs": [x for trail in range(256) for x in (0x8F, lead, trail)]}
                yield {"op": "encoding.decode", "a": name, "xs": [0x1B, 0x24, 0x42] + [x for trail in range(0x21, 0x7F) for x in (lead & 127, trail)]}
        for _ in range(300):
            pool = rng.choice((range(256), (0x1B, 0x28, 0x24, 0x42, 0x4A, 0x49, 0x40, 0x30, 0x7E, 0x5C, 0x0E), (0x81, 0x30, 0x39, 0xFE, 0x95, 0xE3, 0x41),
                               (0xEF, 0xBB, 0xBF, 0xFE, 0xFF, 0x30), (0x8E, 0x8F, 0xA1, 0xDF, 0xFE, 0x40), (0xD8, 0xDC, 0x00, 0x41)))
            yield {"op": "encoding.decode", "a": name, "xs": [rng.choice(pool) for _ in range(rng.randrange(14))]}
            yield {"op": "encoding.encode", "a": name, "b": string("aZ\\~¥‾日本ｶﾞ−é€한汉𠮷\x0e\x1b�", 12)}
        for s in scalars():
            if ord(s[0]) < 0x30000 or rng.random() < .02:
                yield {"op": "encoding.encode", "a": name, "b": s}
    # gb18030 の 4 バイト文字は、BMP の全部と、その先の端を通す。
    for at in range(0, 39600, 128):
        yield {"op": "encoding.decode", "a": "gb18030", "xs": [x for p in range(at, at + 128) for x in (0x81 + p // 12600, 0x30 + p // 1260 % 10, 0x81 + p // 10 % 126, 0x30 + p % 10)]}
    for p in (188999, 189000, 1237575, 1237576, 1587599):
        yield {"op": "encoding.decode", "a": "gb18030", "xs": [0x81 + p // 12600, 0x30 + p // 1260 % 10, 0x81 + p // 10 % 126, 0x30 + p % 10]}


def winnow():
    def tree(depth):
        kind = rng.randrange(6 if depth else 3)
        if kind == 0:
            return str(rng.randrange(1000)) + rng.choice(("", "", ".5", ".07"))
        if kind == 1:
            return "'" + string("a (]日", 4) + "'"
        if kind == 2:
            return str(rng.randrange(10))
        if kind == 3:
            return "(" + tree(depth - 1) + rng.choice(("", " ")) + ")"
        if kind == 4:
            return rng.choice(("f", "関数")) + "[" + ",".join(tree(depth - 1) for _ in range(rng.randrange(1, 4))) + "]"
        return tree(depth - 1) + rng.choice((" + ", "-", " +")) + tree(depth - 1)

    for n in range(6000):
        s = tree(4)
        if n % 2:  # 半分は壊す
            at = rng.randrange(len(s))
            s = s[:at] + rng.choice(("", "(", ")", ",", "[", "]", "'", ".", "+", "x", " ")) + s[at + rng.randrange(2):]
        yield {"op": "winnow", "a": s}


def bits(x):
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def complex_():
    edge = (0.0, -0.0, 1.0, -1.0, 2.0, 1e-300, 1e200, math.inf, -math.inf, math.nan, 0.5, math.pi)
    for n in range(6000):
        xs = [rng.uniform(-5, 5) if rng.random() < .8 else rng.choice(edge) for _ in range(4)]
        yield {"op": "complex", "xs": [*map(bits, xs)]}
        # 1e200 乗の偏角は、最後の桁の違いだけで変わる。
        yield {"op": "complex.near", "xs": [*map(bits, (min(x, 9.0) if x < math.inf else x for x in xs)), rng.randrange(17)]}
    for _ in range(4000):
        part = lambda: rng.choice(("", "1", "2.5", "-3", "1e3", "2e-2", "4E+1", ".5", "7.", "x")) + rng.choice(("", "i", "j"))
        yield {"op": "complex.parse", "a": part() + rng.choice(("+", "-", " + ", " - ", "", "+-")) + part()}


def bidi():
    marks = "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200b\u200f\u061c"
    pools = ("ab אב 12", "aא1(b)[ב] 〈〉⟨⟩", "aאع1٢+,%$ \u0300\t\n", marks + "aא1(ع) ", marks + "aאع1٢+,%\u0300 (]\t\n", "\u202b\u2067\u202e\u2068א")
    for n in range(24000):
        yield {"op": "bidi", "b": string(pools[n % 6], (8, 20, 60)[n % 3]), "n": n % 7 % 3}
    for depth in (59, 60, 61, 62, 63, 64, 123, 124, 125, 126, 130):  # 入れ子の上限
        for opener, closer in ("()", "\u202b\u202c", "\u2067\u2069", "\u202a\u202c", "\u2068\u2069"):
            for n in range(3):
                yield {"op": "bidi", "b": "a" + (opener + "א") * depth + "1" + (closer + "b") * depth, "n": n}
    for s in scalars():
        yield {"op": "bidi", "b": "".join(f"א1{c}1a{c}(\n" for c in s if ord(c) < 0x20000 or ord(c) > 0xDFFFF or ord(c) % 97 == 0)}


def linebreak():
    # 分類ごとの代表。組み合わせで規則を通す。
    kinds = ("a\n\r\u0085\x0b \u200b\u2060\u00a0\u0301\u200d", "a-\u2010\t\u3005´\u2014\U0001f2ff\ufffc}）)!…,(「\"«»‘’/1%$א漢👍🏽",
             "각가각🇯🇵aᬅ᭄ᬓ◌ᯀ᯲𑀫𑁆\u11f02\u11f42\u11f04", "$1,2.3(4)-5/6%£ ", "א-א a-b「”“漢”「", "a （漢)\"'!?.:;", "«‹ » › \"（漢a，1")
    for n in range(30000):
        pool = kinds[n % 7] if n % 3 else "".join(kinds)
        yield {"op": "linebreak", "b": string(pool, (4, 9, 24)[n % 3])}
    # icu_segmenter の分類は Unicode 17、こちらの表は 18。この間に決まった文字と、分類が変わった 3 文字は比べない。
    for s in scalars():
        yield {"op": "linebreak", "b": "".join(f"a{c}漢{c}1(" for c in s if unicodedata.category(c) != "Cn" and c not in "\xb7\u0387\ufe51")}


def smawk():
    for _ in range(2000):
        xs = sorted(nums(40, rng.choice((5, 60, 1000)))) or [1]
        yield {"op": "smawk", "xs": xs, "ys": sorted(nums(40, 60)) or [2], "n": rng.randrange(30)}


def textwrap_():
    # 幅の数え方が違う文字(国旗、結合絵文字、ソフトハイフン)は入れない。
    prose = ["To", "be", "or", "not", "well-known", "a-", "-b", "1-2-3", "e\u0301tude", "internationalization", "今日は、", "晴れです。", "（笑）", "\x1b[31mred\x1b[0m",
             "\x1b]8;;http://x-y.z\x1b\\link\x1b]8;;\x07", "", "", "$1,000", "👍", "\x1bM"]
    for n in range(24000):
        same = rng.randrange(4)
        first, rest = rng.choice(((0, 0), (0, same), (same, same), (same, 0), (1, 2)))
        ending = ("\n", "\r\n")[n % 2]
        lines = [" ".join(rng.choice(prose) for _ in range(rng.randrange(9))) for _ in range(rng.choice((1, 1, 1, 2, 3)))]
        # ハイフンで終わる行では、Rust 版は最後の空白での切れ目を落とす。
        lines = [line + "." if line.endswith("-") else line for line in lines]
        # 2 段落目の先頭行の幅を、Rust 版は initial_indent の分で決める。字下げの幅が違うと行からはみ出すので、比べない。
        if len(lines) > 1 and (first, rest) != (1, 2):
            first = rest
        costs = [0] * 4 if rng.random() < .5 else [rng.randrange(1, 100), rng.randrange(1, 100), rng.randrange(1, 9), rng.randrange(100)]
        options = [first, rest, rng.randrange(2), rng.randrange(2), rng.randrange(2), rng.randrange(4) + 4 * (n % 2), *costs]
        width = rng.choice((1, 5, 10, 20, 40))
        if width == 1:  # 字下げで幅が 0 になると、Rust 版は結合文字を切り離す
            options[0] = options[1] = 0
        case = {"b": ending.join(lines), "xs": options, "n": width}
        yield {"op": "textwrap", **case}
        if n % 4 == 0:
            comment = ending.join(rng.choice(("// ", "// ", "  * ", "    ", "> ")) + rng.choice(("", " ")) + line for line in lines) + rng.choice(("", ending))
            yield {"op": "textwrap.lines", **case, "a": rng.choice(("> ", "// ", "\t")), "b": comment, "n": max(width, 10)}
            options[2], options[3], options[5] = 1, 0, options[5] & 5  # 列より広い行ができると、Rust 版は桁あふれで止まる
            yield {"op": "textwrap.columns", **case, "ys": [rng.randrange(1, 5)], "n": rng.choice((40, 60, 80))}


def floats(xs):
    return [struct.unpack("<d", struct.pack("<Q", x))[0] for x in xs]


# 三角関数などの最後の桁は、数学ライブラリごとに違う。許す幅は複素数の大きさに対して取る。
def near(want, got, width):
    for i in range(0, len(want), 2):
        pairs = [*zip(floats(want[i:i + 2]), floats(got[i:i + 2]))]
        size = max((abs(x) for p in pairs for x in p if math.isfinite(x)), default=0)
        if not all(repr(a) == repr(b) or abs(a - b) <= width * size for a, b in pairs):
            return False
    return True


def same(case, want, got):
    if want == got:
        return True
    want, got = parsed(want), parsed(got)
    if case["op"] in suites.SAME:
        return suites.SAME[case["op"]](case, want, got)
    if case["op"] in ("complex", "complex.near"):
        return near(want, got, 0 if case["op"] == "complex" else 1e-11)
    if case["op"] == "ddsketch":
        return want[0] == got[0] and near(want[1:], got[1:], 1e-11)
    if case["op"] == "distr":
        return near(want, got, 1e-11)
    if case["op"] == "bzip2":
        # 同じ並びの繰り返しでは、等しい回転のどれを元の位置とするかが違いうる。
        return len(want) == len(got) and bz2.decompress(bytes(got)) == bytes(case["xs"])
    return want == got


SUITES = [itertools, smallvec, shlex, heck, strsim, normalization, segmentation, crc, bs58, cobs, bzip2, lzw, ucd, stringprep, truncate, rng_, distr, seahash, approx, js_number, color_quant, ddsketch, ndarray_, email, unit_prefix, half, humantime, encoding, winnow, complex_, bidi, linebreak, smawk, textwrap_, *suites.ALL]


def rust():
    subprocess.run(["cargo", "build", "--release", "--locked", "--quiet"], cwd=HERE, check=True,
                   env={**os.environ, "CARGO_TARGET_DIR": str(OUT)})
    return OUT / "release/oracle"


def blood():
    exe = OUT / "blood"
    subprocess.run(["blood", "build", "oracle.main", "--release", "-o", exe],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    return exe


def parsed(line):
    # 制御文字のエスケープの書き方は JSON の書き手ごとに違うので、値として比べる。
    try:
        return json.loads(line)
    except ValueError:
        return line


def compare(suite, exes):
    """1 つの移植について入力を作り、両方の実装に与える。操作ごとの件数、文字が違っても同じと見なした件数、食い違いの (入力, Rust, Blood) を返す。"""
    rng.seed(suite.__name__)
    cases = [*suite()]
    path = OUT / (suite.__name__ + ".jsonl")
    path.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases))
    runs = [subprocess.Popen([exe, path], stdout=subprocess.PIPE) for exe in exes]
    with ThreadPoolExecutor() as pool:
        want, got = pool.map(lambda run: run.communicate()[0].decode().split("\n"), runs)
    if any(run.returncode for run in runs) or not len(cases) + 1 == len(want) == len(got):
        raise RuntimeError(f"{suite.__name__}: {len(cases)} cases, rust {len(want)} lines, blood {len(got)} lines")
    differ = [(c, w, g) for c, w, g in zip(cases, want, got) if w != g]
    bad = [d for d in differ if not same(*d)]
    count = lambda rows: Counter(c["op"] for c, *_ in rows)
    return Counter(c["op"] for c in cases), count(differ) - count(bad), bad


def main(only):
    if only - {suite.__name__ for suite in SUITES}:
        raise SystemExit("suites: " + " ".join(suite.__name__ for suite in SUITES))
    OUT.mkdir(parents=True, exist_ok=True)
    suites = [suite for suite in SUITES if not only or suite.__name__ in only]
    with ThreadPoolExecutor() as pool:
        exes = [f.result() for f in (pool.submit(rust), pool.submit(blood))]
    total = failures = loose = 0
    with ProcessPoolExecutor() as pool:
        for counts, near_enough, bad in pool.map(compare, suites, [exes] * len(suites)):
            for c, w, g in bad[:10]:
                for line in (json.dumps(c, ensure_ascii=False), "rust :  " + w, "blood:  " + g):
                    print(line if len(line) < 500 else line[:500] + " ...", file=sys.stderr)
            failed = Counter(c["op"] for c, _, _ in bad)
            for op, n in counts.items():
                print(f"{op}: {n - failed[op]}/{n}" + (f" ({near_enough[op]} not byte for byte)" if near_enough[op] else ""))
            total += counts.total()
            loose += near_enough.total()
            failures += len(bad)
    if failures:
        raise SystemExit(f"{failures} of {total} cases differ")
    print(f"all {total} cases match, {loose} of them within a tolerance or a known difference")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
