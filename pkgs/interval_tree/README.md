# interval_tree

Finds which of many intervals overlap a point or a range. It is built once and then only read.

A port of the Rust crate [`sif-itree`](https://crates.io/crates/sif-itree) 0.4.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@interval_tree-v0.1.0 --path pkgs/interval_tree
```

```blood
let t: interval_tree.IntervalTree<u64, str> = interval_tree.IntervalTree.from_vec([
    interval_tree.Item { start: 9, end: 12, value: "standup" },
    interval_tree.Item { start: 11, end: 14, value: "lunch" },
    interval_tree.Item { start: 15, end: 18, value: "review" },
])
let found: Vec<str> = []
let _ = t.query(12, 16) { x => found.push(x.value.clone()); true }
found.sort()
found // => ["lunch", "review"]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Build a tree of 5,000 intervals | `sif-itree` 0.4.1 | 0.86 |
| `query` | 2,000 queries of 5,000 intervals | `sif-itree` 0.4.1 | 0.75 |
<!-- /speed -->

## Differences from the crate

- `query` takes a range without its end and `query_closed` one with its end. The crate decides this by the type of the range.
- The closure returns `false` to stop. In the crate it returns a `ControlFlow`.
- As in the crate, `query_closed` also returns intervals that end exactly at the start of the range.
- Intervals with the same start can be stored in another order than in the crate.
- To change the set after it is built, use [`rangemap`](../rangemap) for ranges that do not overlap, or [`rtree`](../rtree).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
