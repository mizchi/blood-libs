# segment_tree

Lists that answer questions about any part of them quickly while the values change: sums, the smallest or largest value, or anything else that can be joined.

A port of the Rust crate [`ac-library-rs`](https://crates.io/crates/ac-library-rs) 0.2.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@segment_tree-v0.1.0 --path pkgs/segment_tree
```

```blood
let heights = segment_tree.SegmentTree.from_vec([segment_tree.Max { value: h } for h in [3i64, 7, 2, 5]])
heights.join(2, 4).value // => 5
heights.set(2, segment_tree.Max { value: 9 })
heights.join(0, 4).value // => 9
heights.max_right(0) { h => h.value < 9 } // => 2
```

Changing a whole range at once takes a `LazySegmentTree`:

```blood
let start: Vec<segment_tree.Stats> = [segment_tree.Stats.of(x) for x in 0i64..10]
let t: segment_tree.LazySegmentTree<segment_tree.Stats, segment_tree.Add> = segment_tree.LazySegmentTree.from_vec(move start)
t.apply_range(3, 6, segment_tree.Add { value: 100 })
t.join(0, 10).sum // => 345
t.join(4, 8).min // => 6
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `fenwick` | Add to 5,000 of 4,096 numbers, sum a prefix each time | `ac-library-rs` 0.2.0 | 0.83 |
| `join` | Set 5,000 of 4,096 numbers, ask for the least of a range each time | `ac-library-rs` 0.2.0 | 1.11 |
| `lazy` | 2,000 changes and queries of ranges of 4,096 numbers | `ac-library-rs` 0.2.0 | 0.78 |
<!-- /speed -->

## Differences from the crate

From the crate come `SegmentTree`, `LazySegmentTree` and `Fenwick` (`FenwickTree`). The other parts of the library are not here: for graphs there is `pkg/graph`, for connected groups [`union_find`](../union_find), and for text [`suffix_array`](../suffix_array).

Ready to use are `Sum`, `Min`, `Max` and `Stats` (all three at once), and the changes `Add` and `Assign` for the lazy tree. Any other kind is an `impl` of `Monoid`, and of `Action` for changes. `apply` of a change gets the number of values below the node, so that the values themselves do not have to carry it. `max_right` and `min_left` do not ask about the empty part.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
