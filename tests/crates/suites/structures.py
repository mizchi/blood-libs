"""データ構造"""
from cases import octets, rng, string


def _steps(most, *sides):
    """操作の列。1 つの操作は、それぞれ sides 未満の数の組。"""
    return [rng.randrange(n) for _ in range(rng.randrange(1, most + 1)) for n in sides]


def litemap():
    for _ in range(3000):
        yield {"op": "litemap", "xs": _steps(30, 7, 17, 17)}


def ring_buffer():
    for _ in range(3000):
        yield {"op": "ring_buffer", "xs": _steps(40, rng.choice((4, 11)), 7)}


def linked_list():
    for _ in range(3000):
        yield {"op": "linked_list", "xs": _steps(40, rng.choice((9, 10)), 40, 40)}


def ordered_multimap():
    for _ in range(3000):
        yield {"op": "ordered_multimap", "xs": _steps(40, rng.choice((7, 10)), rng.choice((3, 20)), 9)}


def hashbag():
    for _ in range(3000):
        yield {"op": "hashbag", "xs": _steps(30, 2, 6, 6, 5)}


def grid():
    for _ in range(3000):
        yield {"op": "grid", "xs": _steps(25, rng.choice((4, 15)), 6)}


def arena_tree():
    for _ in range(3000):
        yield {"op": "arena_tree", "xs": _steps(30, 13, 40, 40)}


def _nums(most, below):
    return [rng.randrange(below) for _ in range(rng.randrange(most + 1))]


def min_max_heap():
    for _ in range(3000):
        yield {"op": "min_max_heap", "ys": _nums(40, 90), "xs": _steps(40, rng.choice((4, 8)), rng.choice((5, 90)))}


def interval_tree():
    for _ in range(2000):
        ends = [sorted((rng.randrange(40), rng.randrange(40))) for _ in range(rng.randrange(20))]
        steps = [(rng.randrange(5), *sorted((rng.randrange(42), rng.randrange(42)))) for _ in range(rng.randrange(1, 30))]
        yield {"op": "interval_tree", "ys": sum(ends, []), "xs": [x for s in steps for x in s]}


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


def _words(most):
    letters = rng.choice(("ab", "abcd", "abcdefghijklmnopqrstuvwxyz", "aé日本😀", "tT/.-\x01~|"))
    return sorted({string(letters, rng.choice((3, 9))) for _ in range(rng.randrange(most + 1))}, key=str.encode)


def double_array():
    for i in range(1500):
        # crate は空の一覧を断る。
        words = [w for w in _words(rng.choice((5, 80, 400))) if w] or ["a"]
        yield {"op": "double_array", "ss": words, "xs": [rng.randrange(1 << 31) for _ in words], "a": string("abcdé日", 8), "n": i}


def xor_filter():
    for _ in range(600):
        yield {"op": "xor_filter", "xs": [rng.randrange(1 << 53) for _ in range(rng.randrange(rng.choice((3, 12, 60, 900, 3000))))], "ys": _nums(20, 1 << 53)}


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


def fst():
    for _ in range(2000):
        words = _words(rng.choice((5, 80, 400)))
        yield {"op": "fst", "ss": words, "xs": [rng.randrange(rng.choice((9, 300, 1 << 53))) for _ in words], "a": string("abcé日t", 4), "b": string("abcdé日", 5)}


def fst_set():
    for _ in range(1500):
        words = _words(rng.choice((5, 80, 1500)))
        yield {"op": "fst_set", "ss": words, "a": string("abé日", 5), "b": string("abcé", 3), "n": rng.randrange(4)}


def fst_merge():
    for _ in range(1500):
        words = _words(60)
        yield {"op": "fst_merge", "ss": words, "xs": [rng.randrange(16) for _ in words]}
