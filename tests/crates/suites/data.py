"""データ構造・統計・幾何・言語タグ"""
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


SAME = {"hdr.decode": _hdr_decode_same}
