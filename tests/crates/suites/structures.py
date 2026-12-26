"""データ構造"""
from cases import rng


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
