"""データ構造"""
from cases import octets, rng, string


def _steps(most, *sides):
    """操作の列。1 つの操作は、それぞれ sides 未満の数の組。"""
    return [rng.randrange(n) for _ in range(rng.randrange(1, most + 1)) for n in sides]


def linked_list():
    for _ in range(3000):
        yield {"op": "linked_list", "xs": _steps(40, rng.choice((9, 10)), 40, 40)}


def _nums(most, below):
    return [rng.randrange(below) for _ in range(rng.randrange(most + 1))]


def segment_tree():
    for _ in range(3000):
        yield {"op": "segment_tree", "ys": _nums(rng.choice((4, 20, 70)), 100), "xs": _steps(20, 5, 71, 71, 100)}


def ranked_set():
    for _ in range(2000):
        yield {"op": "ranked_set", "ys": _nums(rng.choice((10, 400)), 300), "xs": _steps(30, rng.choice((5, 6)), 300)}


def persistent_map():
    for _ in range(2000):
        yield {"op": "persistent_map", "xs": _steps(40, rng.choice((4, 7)), rng.choice((9, 60)), 9, 40)}


def persistent_sorted():
    for _ in range(2000):
        yield {"op": "persistent_sorted", "xs": _steps(40, rng.choice((4, 7)), rng.choice((9, 60)), 9, 40)}


def persistent_vector():
    for _ in range(1000):
        yield {"op": "persistent_vector", "xs": _steps(25, rng.choice((6, 7)), rng.choice((9, 1200)), 40)}


def suffix_array():
    for i in range(3000):
        text = string(rng.choice(("a", "ab", "abc", "abcdefgh", "a\x00é")), rng.choice((5, 40, 300)))
        if i % 9 == 0:
            text = text[:rng.randrange(1, 20)] * rng.randrange(1, 20)
        yield {"op": "suffix_array", "p": [*text.encode()] if i % 7 else octets(400), "q": [*text[:rng.randrange(4)].encode()]}


def rank_bits():
    for _ in range(1500):
        n = rng.choice((rng.randrange(70), rng.randrange(1200), 512, 1024, 4096))
        dense = rng.choice((0, 1, 2, 9, 15, 16))
        yield {"op": "rank_bits", "xs": [int(rng.randrange(16) < dense) for _ in range(n)], "ys": [rng.randrange(n + 3) for _ in range(20)]}


def elias_fano():
    for _ in range(2000):
        top = rng.choice((5, 300, 100000, 1 << 50))
        xs = sorted(rng.randrange(top) for _ in range(rng.randrange(1, rng.choice((6, 100, 700)))))
        yield {"op": "elias_fano", "xs": xs, "ys": [rng.choice((rng.randrange(top + 3), rng.choice(xs) + rng.randrange(2))) for _ in range(20)]}


def wavelet():
    for _ in range(1500):
        top, n = rng.choice((2, 5, 300, 1 << 40)), rng.randrange(1, rng.choice((6, 100, 700)))
        xs = [rng.randrange(top) for _ in range(n)]
        yield {"op": "wavelet", "xs": xs, "ys": [y for _ in range(8) for y in (*sorted((rng.randrange(n + 1), rng.randrange(n + 1))), rng.choice(xs), rng.randrange(6))]}
