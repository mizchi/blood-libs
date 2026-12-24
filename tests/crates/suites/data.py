"""データ構造・統計・幾何・言語タグ"""
import itertools
import math
import re
import struct

from cases import mutated, rng, string


def _steps(most, *sides):
    """操作の列。1 つの操作は、それぞれ sides 未満の数の組。"""
    return [rng.randrange(n) for _ in range(rng.randrange(1, most + 1)) for n in sides]


def _is_prime(n):
    return n > 1 and all(n == p or pow(p, n - 1, n) == 1 for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37) if n % p or n == p) and all(n % p or n == p for p in range(2, 100))


def _prime(bits):
    while True:
        n = rng.randrange(1 << bits - 1, 1 << bits) | (bits > 2)
        if _is_prime(n):
            return n


def primes():
    # 強擬素数やカーマイケル数など、判定を誤りやすい合成数。
    hard = [0, 1, 2, 3, 4, 2047, 561, 1373653, 25326001, 3215031751, 2152302898747, 3474749660383, 341550071728321, 3825123056546413051, 18446744073709551557, 18446744073709551615, 18446744073709551533, 4759123141, 1122004669633]
    yield {"op": "primes", "xs": hard, "ys": [4294967291, 4294967279]}
    yield {"op": "primes", "xs": [*range(200)], "ys": []}
    for _ in range(1500):
        xs = [rng.randrange(1 << rng.randrange(1, 65)) for _ in range(6)] + [_prime(rng.randrange(2, 65)) for _ in range(2)]
        e = rng.randrange(2, 20)
        xs += [rng.randrange(1, int((2 ** 64 - 1) ** (1 / e) * .999) + 1) ** e, _prime(max(2, 64 // e)) ** e, (1 << 64) - rng.randrange(1, 1 << 10)]
        ys, left = [], (1 << 64) - 1
        while left.bit_length() > 3 and rng.random() < .85:
            p = _prime(rng.randrange(2, left.bit_length()) if rng.random() < .7 else min(32, left.bit_length() - 1))
            for _ in range(rng.choice((1, 1, 2, 3))):
                if p <= left:
                    ys.append(p)
                    left //= p
        yield {"op": "primes", "xs": xs, "ys": ys}


def bimap():
    for _ in range(3000):
        yield {"op": "bimap", "xs": [rng.choice((0, 0, 0, 1, 2, 3, 4, 5)) if k % 3 == 0 else x for k, x in enumerate(_steps(25, 6, 9, 9))]}


def priority_queue():
    for _ in range(3000):
        yield {"op": "priority_queue", "xs": _steps(40, 6, rng.choice((4, 30)), 20)}


def rangemap():
    for _ in range(3000):
        yield {"op": "rangemap", "xs": _steps(20, 8, 20, 21, 3)}


def union_find():
    for _ in range(3000):
        yield {"op": "union_find", "xs": _steps(40, 8, 99, 99)}


def interner():
    for _ in range(1500):
        yield {"op": "interner", "ss": [string("ab", 5) + rng.choice(("", "", "あ", "\0")) for _ in range(rng.randrange(70))]}


def _hdr_shape(n):
    if rng.random() < .3:
        return [0, 0, rng.randrange(6 if n % 9 == 0 else 4)]
    low = rng.choice((1, 1, 1, 2, 1000, 1023, 1024, rng.randrange(1, 1 << 20)))
    return [low, low * rng.choice((2, 2, 3, 100, 12345, 1 << 20)) + rng.randrange(50) - (rng.random() < .02) * low, rng.choice((0, 1, 2, 2, 3, 3, 4, 5, 6) if n % 9 == 0 else (0, 1, 2, 3))]


def hdr():
    for n in range(2500):
        top = 1 << rng.choice((4, 10, 20, 30, 61))
        # 63 ビット目まで使う枠の上端を、Rust 版は 1 小さく返す。そこには触れない。
        shapes = _hdr_shape(n) + _hdr_shape(n)
        # low が 2 以上のとき、Rust 版は 0 だけを記録した最大値を、同じ枠の 1 などと区別して返す。
        least = max(shapes[0], shapes[3]) > 1
        values = [rng.randrange(least, rng.choice((9, top, top))) for _ in range(rng.randrange(30))]
        interval = rng.choice((0, top // rng.randrange(1, 40), top))
        yield {"op": "hdr", "xs": shapes + values, "n": interval, "ys": [rng.randrange(2 * top) for _ in range(3)] + values[:2]}


def _varint(x):
    out = []
    while x > 127 and len(out) < 8:
        out.append(x & 127 | 128)
        x >>= 7
    return out + [x]


def hdr_decode():
    from zlib import compress
    for n in range(2500):
        low, high, digits = _hdr_shape(n)
        body = [b for _ in range(rng.randrange(12)) for b in _varint(rng.choice((0, 2, 2 * rng.randrange(1 << rng.randrange(1, 49)), 2 * rng.randrange(1, 500) - 1)))]
        if rng.random() < .2:
            body = mutated(body, range(256))
        size = len(body) + (rng.randrange(-2, 3) if rng.random() < .1 else 0)
        head = [0x1c849313, max(size, 0), rng.random() < .03, digits]
        plain = b"".join(int(x).to_bytes(4, "big") for x in head) + (low or 1).to_bytes(8, "big") + max(high, 2).to_bytes(8, "big") + bytes.fromhex("3ff0000000000000" if rng.random() < .97 else "4000000000000000") + bytes(body)
        if rng.random() < .3:
            packed = compress(plain)
            plain = bytes.fromhex("1c849314") + (len(packed) - (rng.random() < .1)).to_bytes(4, "big") + packed
        yield {"op": "hdr.decode", "p": [*(plain if rng.random() < .9 else plain[:rng.randrange(len(plain))])]}


def atlas():
    # Rust 版は、高さがちょうど 65535 の棚を使えない。
    for _ in range(1500):
        width, height = rng.choice(((64, 64), (256, 256), (100, 300), (1024, 512), (2048, 2048), (60000, 30)))
        most = rng.choice((12, 40, 90, 700))
        steps = [v for _ in range(rng.randrange(60)) for v in (rng.randrange(10), rng.randrange(most), rng.randrange(rng.choice((most, 20))))]
        yield {"op": "atlas", "xs": steps, "ys": [width, height, rng.choice((1, 1, 2, 4, 7)), rng.choice((1, 1, 2, 5)), rng.randrange(2), rng.choice((1, 1, 2, 3))]}


def rtree():
    for n in range(1200):
        first = rng.choice((0, 1, 16, 17, rng.randrange(400)))
        side, size = rng.choice((8, 40, 300)), rng.choice((1, 6, 60))
        kinds = rng.choice(((0, 1, 2, 3, 5, 6, 7), (0, 1, 2, 5, 7), (3, 4, 3, 4, 5, 6, 7, 0), range(8)))
        steps = [v for k in range(first + rng.randrange(rng.choice((30, 200)))) for v in [rng.choice(kinds), *(rng.randrange(side) for _ in range(3)), *(rng.randrange(size * (1 + (k >= first))) for _ in range(3))]]
        yield {"op": f"rtree.{2 + n % 2}", "xs": steps, "n": first}


def rope():
    alphabet = ["a", "bc", " ", "é", "あ", "😀", "\n", "\r", "\r\n", "\n\r", "\v", "\f", "\x85", "\u2028", "\u2029"]
    for _ in range(1200):
        some = rng.sample(alphabet, rng.randrange(1, 9))
        ss = [string(some, rng.choice((0, 5, 900, 3000, 9000)))] + [string(some, rng.choice((1, 2, 5, 40, 1500))) for _ in range(5)]
        # 上限を長さの少し上に置き、範囲を外れるものも混ぜる。
        most = len(ss[0]) + 60
        steps = []
        for _ in range(rng.randrange(1, 40)):
            a = rng.randrange(rng.choice((most, most, 40)))
            steps += [rng.randrange(7), a, a + rng.choice((0, 1, 3, 30, 1200, -1 if a else 0)), rng.randrange(1, 6)]
        yield {"op": "rope", "ss": ss, "xs": steps}


def cassowary():
    for n in range(2500):
        fixed = n % 2
        count = rng.randrange(1, 8)
        most = rng.choice((10, 100, 1000))
        def number():
            return float(rng.randrange(-most, most + 1)) if rng.random() < .8 else rng.uniform(-most, most)
        def strength():
            # 強さがどれも違えば、最もよい置き方は 1 つに決まる。
            top = rng.choice((1.0, 1000.0, 1e6))
            return top * rng.uniform(.5, 5) if fixed else top
        xs, fs = [], []
        if fixed:
            for v in range(count):
                xs += [0, 2, v, 0, 0]
                fs += [1.0, 0.0, 0.0, number(), rng.uniform(.001, .1)]
        for _ in range(rng.randrange(1, 30)):
            op, some = rng.choice((0, 0, 1, 2, 3, 4, 5, 6, 7)), rng.choices(range(count), k=3)
            if fixed and op == 4 and some[0] * 7 + some[1] < count:
                op = 0
            required = rng.random() < .4
            xs += [op, rng.choice((0, 1, 2)), *some]
            fs += [rng.choice((1.0, -1.0, 1.0, 2.0, 0.5)), rng.choice((0.0, 1.0, -1.0, -1.0, 3.0)), rng.choice((0.0, 0.0, 1.0, -1.0)), number(), 1001001000.0 if required and (op < 5 or rng.random() < .05) else strength()]
        yield {"op": "cassowary.fixed" if fixed else "cassowary", "xs": xs, "fs": fs, "n": count}


def bm25():
    for _ in range(1500):
        words = ["あ", "the", "cat", *"abcdefghijklm"][:rng.randrange(1, 17)]
        xs, ss = [], []
        for _ in range(rng.randrange(60)):
            op = rng.choice((0, 0, 1, 2, 3, 3))
            xs += [op, rng.randrange(20)]
            ss.append(" ".join(rng.choices(words, weights=range(1, len(words) + 1), k=rng.randrange(rng.choice((2, 8, 40))))))
        yield {"op": "bm25", "xs": xs, "ss": ss, "fs": [rng.choice((1.2, 1.2, 0.0, 2.5)), rng.choice((.75, .75, 0.0, 1.0)), rng.choice((0.0, 0.0, 5.0, 256.0))]}


def _bits(x):
    """serde_json は f64 を 1 ビットずらして読むことがあるので、正確に渡したい値はビット列にする。"""
    return struct.unpack("Q", struct.pack("d", x))[0]


def robust():
    # 半径 25 の円周や、半径 9 の球面の上にある整数の点。丸めのない値では行列式がちょうど 0 になる。
    ring = [(x, y) for x in range(-25, 26) for y in range(-25, 26) if x * x + y * y == 625]
    ball = [(x, y, z) for x in range(-9, 10) for y in range(-9, 10) for z in range(-9, 10) if x * x + y * y + z * z == 81]
    for k in range(6000):
        n = 2 + k % 2
        kind = rng.randrange(5)
        if kind == 0:
            points = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n + 2)]
        elif kind == 1:
            points = [[*p] for p in rng.choices(ring if n == 2 else ball, k=n + 2)]
        elif kind == 2:
            points = [[rng.randrange(-3, 4) for _ in range(n)] for _ in range(n + 2)]
        else:
            # 初めの点と次の点の間を内分した点。ほぼ一直線、またはほぼ同じ平面に並ぶ。
            points = [[rng.uniform(-9, 9) for _ in range(n)] for _ in range(n)]
            while len(points) < n + 2:
                t = [rng.random() for _ in points[:n]]
                points.append([sum(w * p[i] for w, p in zip(t, points)) / sum(t) for i in range(n)])
        scale, shift = 2.0 ** rng.choice((0, 0, -30, 40)), rng.choice((0, 0, 1000, 1e9))
        points = [[(v + shift) * scale for v in p] for p in points]
        for p in points:
            for i in range(n):
                # 0 の隣は非正規化数で、掛けると消える。
                if p[i] and rng.random() < .1:
                    p[i] = math.nextafter(p[i], rng.choice((-math.inf, math.inf)))
        rng.shuffle(points)
        yield {"op": "robust", "n": n, "xs": [_bits(v) for p in points for v in p]}


def _shape():
    return rng.choice((1.0, 2.0, .5, rng.uniform(.01, 1), rng.uniform(.3, 20), float(rng.randrange(1, 40)), rng.uniform(1, 300)))


def _share():
    return rng.choice((rng.random(), rng.random(), rng.random(), .5, 10 ** rng.uniform(-9, 0)))


def special():
    yield {"op": "special", "fs": [1.0, 0.0, 0.0, 0.0, 1.0, -1.0, 2.0, 1.0, 1.0, 1.0, 3.0, 1.5]}
    for _ in range(1000):
        fs = []
        for _ in range(3):
            a = _shape()
            fs += [a, _shape(), rng.choice((a * rng.uniform(.2, 2), rng.uniform(.01, 30))), _share()]
        yield {"op": "special", "fs": fs}


def stats():
    for n in range(4400):
        kind = n % 22
        whole = kind > 16
        place, a, b = rng.choice((0.0, rng.uniform(-9, 9))), _shape(), _shape()
        size = rng.choice((1.0, rng.uniform(.1, 9)))
        # 位置の要る分布、範囲を持つ分布、確率の要る分布。
        first = {2: [place, place + size, 0.0], 3: [place, place + size, place + size * rng.choice((0.0, 1.0, rng.random()))], 8: [place, size, a], 21: [90.0, 30.0, 20.0]}.get(kind)
        if kind == 21:
            all_ = rng.randrange(2, rng.choice((10, 200)))
            first = [float(all_), float(rng.randrange(all_ + 1)), float(rng.randrange(all_ + 1))]
        elif first is None:
            first = [place, size, 0.0] if kind in (0, 1, 11, 12, 13, 16) else [float(rng.randrange(1, 80)) if kind == 18 else a, rng.uniform(.01, 1) if whole else b if kind in (9, 10) else size if kind != 15 else b, 0.0]
        if rng.random() < .05 and kind < 18:
            first[rng.randrange(1 if kind in (4, 7, 17) else 2)] = rng.choice((-1.0, 0.0)) if kind not in (0, 1, 2, 3, 8, 11, 12, 13, 16) else 1e99
        middle = {5: a * size, 7: a, 17: a, 18: first[0] / 2, 20: a, 21: first[2] / 2}.get(kind, 1.0)
        fs = []
        for _ in range(4):
            x = place + size * rng.gauss(0, 2) if kind in (0, 2, 3, 8, 11, 12, 13, 16) else rng.random() if kind == 10 else middle * rng.expovariate(1)
            if rng.random() < .1:
                x = rng.choice((-1.0, 0.0, 1.0, x * 5))
            p = _share()
            # 左右対称な超幾何分布の中央では、Rust 版の cdf が丸めで 1/2 に届かないことがある。
            fs += [float(round(x)) if whole and rng.random() < .9 else x, .49 if kind == 21 and p == .5 else p]
        yield {"op": "stats", "n": kind, "fs": first + fs}


def lab():
    def colour():
        spread = rng.choice((1, 10, 128, 128))
        # 灰色や、軸の上の色も試す。
        return [rng.uniform(0, 100)] + [rng.choice((0., rng.uniform(-spread, spread), rng.uniform(-spread, spread), rng.uniform(-spread, spread))) for _ in range(2)]
    for _ in range(3000):
        x, y = colour(), colour()
        if rng.random() < .4:
            y = [v + rng.uniform(-3, 3) for v in x]
        weights = [rng.choice((1., 2., rng.uniform(.5, 3))) for _ in range(2)]
        xyz = [rng.random() * rng.choice((1, 1, .02)) for _ in range(3)]
        yield {"op": "lab", "fs": x + y + weights + xyz + [rng.uniform(0, 100), rng.uniform(0, 181), rng.uniform(0, 360)]}


def _tag():
    letters, digits = "abcdefghijklmnopqrstuvwxyz", "0123456789"
    def word(least, most, alphabet):
        return "".join(rng.choices(alphabet, k=rng.randrange(least, most + 1)))
    language = rng.choice(("und", "en", "zh", "sr", "pa", "uz", "ha", "yue", "ru", "ja", "az", "ku", "mn", word(2, 3, letters), word(2, 9, letters)))
    script = rng.choice(("Latn", "Cyrl", "Arab", "Hant", "Hans", "Deva", "Jpan", "Thai", "Mong", "Grek", "Elba", "Brai", word(4, 4, letters)))
    territory = rng.choice(("US", "TW", "CN", "RS", "PK", "IN", "JP", "MN", "IR", "HK", "419", "001", word(2, 2, letters), word(3, 3, digits)))
    variants = [rng.choice(("posix", "windows", "1996", "1901", "rozaj", "macos", word(4, 9, letters + digits))) for _ in range(rng.choice((0, 0, 0, 1, 2, 3)))]
    parts = [language] + [p for p in (script, territory) if rng.random() < .55] + variants
    if rng.random() < .05:
        rng.shuffle(parts)
    tag = "".join(p + rng.choice("---_") for p in parts)[:-1]
    return "".join(rng.choice((c.lower(), c.upper())) for c in tag) if rng.random() < .3 else tag


def langid():
    for _ in range(4000):
        x = _tag()
        shorter = "-".join(p for k, p in enumerate(re.split("[-_]", x)) if k == 0 or rng.random() < .6)
        yield {"op": "langid", "ss": [x, _tag(), shorter if rng.random() < .8 else mutated(x, "aZ19-_$é")]}


def langid_likely():
    """2 文字と 3 文字の言語、2 文字の地域と 3 桁の地域のすべて。"""
    letters, digits = "abcdefghijklmnopqrstuvwxyz", "0123456789"
    tags = ["".join(t) for n in (2, 3) for t in itertools.product(letters, repeat=n)]
    tags += ["und-" + t for t in tags[:676] + ["".join(t) for t in itertools.product(digits, repeat=3)]]
    for k in range(0, len(tags), 12):
        yield {"op": "langid", "ss": tags[k:k + 12]}


def _parts(out):
    """[…] の並びを、括弧の外の文字と、数の表に分ける。"""
    return re.sub(r"\[[^][]*\]", "[]", out), [[int(x) for x in row.split(",") if x] for row in re.findall(r"\[([^][]*)\]", out)]


def _near(rel, least=0.0):
    """f64 のビット列は小さな差を許し、2^52 未満の整数は等しいことを求める。"""
    def close(x, y):
        if x == y:
            return True
        if max(x, y) < 1 << 52:
            return False
        a, b = (struct.unpack("d", struct.pack("Q", v))[0] for v in (x, y))
        return a == b or math.isnan(a) and math.isnan(b) or abs(a - b) <= max(rel * max(abs(a), abs(b)), least)

    def same(case, rust, blood):
        (words, a), (others, b) = _parts(rust), _parts(blood)
        return words == others and [*map(len, a)] == [*map(len, b)] and all(close(x, y) for r, s in zip(a, b) for x, y in zip(r, s))
    return same


def _layout_same(case, rust, blood):
    """最もよい置き方がいくつもありうるので、破った分の和だけを比べる。"""
    def totals(out):
        words, rows = _parts(out)
        return words + "".join(str(r) for r in rows[::2])
    return _near(1e-6, 1e-3)(case, totals(rust), totals(blood))


def _lab_same(case, rust, blood):
    """Rust 版は f32。ΔE は大きな数の差から求めるので、2 乗の誤差が、色の大きさの 2 乗に比例する。"""
    (_, a), (_, b) = _parts(rust), _parts(blood)
    size = max(map(abs, case["fs"][:6])) ** 2
    for (x,), (y,) in zip(a[:5], b[:5]):
        x, y = (struct.unpack("d", struct.pack("Q", v))[0] for v in (x, y))
        # 色相の差の 2 乗が丸めで負になると、Rust 版は NaN を返す。
        if not math.isnan(x) and abs(x * x - y * y) > 2e-5 * y * y + 2e-6 * size + 1e-9:
            return False
    return _near(2e-5, 1e-4)(case, repr(a[5:]), repr(b[5:]))


def _unless(skip, near):
    """near で比べる。ただし skip(case, 列, Rust 版の値, こちらの値) が真の所は、Rust 版の誤りとして除く。"""
    def same(case, rust, blood):
        (words, a), (others, b) = _parts(rust), _parts(blood)
        if words != others or [*map(len, a)] != [*map(len, b)]:
            return False
        for r, s in zip(a, b):
            for i, (x, y) in enumerate(zip(r, s)):
                if skip(case, len(r) > 2 and i, *(struct.unpack("d", struct.pack("Q", v))[0] for v in (x, y))):
                    r[i] = y
        return near(case, repr(a), repr(b))
    return same


def _vanished(x, y):
    """どちらも、桁の残らない非正規化数か 0。"""
    return max(abs(x), abs(y)) < 1e-300


def _stats_skip(case, i, x, y):
    if i < 4 and _vanished(x, y):
        return True
    # 途中の値があふれて、密度が NaN や無限大になる。F 分布では 0 になることもある。
    if i in (0, 1):
        return not math.isfinite(x) and not math.isnan(y) or case["n"] == 9 and x == 0
    # 端の分位数は、1 からの引き算で桁が落ちる。
    return i == 4 and abs(x - y) < 1e-7 * abs(y)


_stats_same = _unless(_stats_skip, _near(1e-9, 1e-12))
# ガンマ関数は 170 の手前であふれる。逆関数は、ガンマ分布では 2^-30、ベータ分布では 1e-7 ほどの誤差が残る。
_special_same = _unless(lambda case, i, x, y: _vanished(x, y) or i == 1 and math.isinf(x) and y > 1e300 or i in (14, 15) and abs(x - y) < 2e-9 + 1e-7 * abs(y) or i == 16 and abs(x - y) < 1e-6 or i in (10, 11, 12) and math.isinf(x) and math.isnan(y), _near(1e-9, 1e-12))


def _hdr_decode_same(case, rust, blood):
    if rust == blood or rust == "error":
        return rust == blood
    if blood != "error":
        # 個数が 2^53 を超えると、Rust 版は丸めの誤差で 1.0 分位を見失い、0 を返す。
        return int(rust[1:].split(",")[0]) > 1 << 53
    # Rust 版は中身がそろった所で読むのをやめ、zlib の末尾の検査をしない。
    from zlib import decompress, error
    try:
        decompress(bytes(case["p"][8:8 + int.from_bytes(case["p"][4:8], "big")]))
    except error:
        return case["p"][3] == 0x14
    return False


SAME = {
    "lab": _lab_same,
    "hdr.decode": _hdr_decode_same,
    # Rust 版の点数は f32。
    "bm25": _near(1e-5),
    # 符号は別の列で正確に比べる。大きさは、決めた所での丸めの誤差に近いので、桁が合えばよい。
    "robust": _near(.5),
    "special": _special_same,
    "stats": _stats_same,
    "cassowary": _layout_same,
    "cassowary.fixed": _near(1e-6, 1e-3),
}
