# rtree

An R*-tree. Out of many boxes or points, it quickly finds those that overlap, lie inside, or are near. In two and three dimensions.

A port of the Rust crate [`rstar`](https://crates.io/crates/rstar) 0.14.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@rtree-v0.1.1 --path pkgs/rtree
```

```blood
let towns: rtree.RTree<[f64; 2], str> = rtree.RTree.new()
let _ = towns.insert(rtree.Bounds.at([18.1, 59.3]), "Stockholm")
let _ = towns.insert(rtree.Bounds.at([12.6, 55.7]), "Copenhagen")
let (id, _) = towns.nearest([11.0, 57.0])[0]
assert towns.value(id) is .Some("Copenhagen")
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `bulk` | Build a tree of 5,000 points | `rstar` 0.14.0 | 1.18 |
| `insert` | Insert 1,000 points one by one | `rstar` 0.14.0 | 2.32 |
| `search` | 200 rectangles and 200 nearest points among 5,000 | `rstar` 0.14.0 | 1.73 |
<!-- /speed -->

## Differences from the crate

Items are referred to by number, also for removal. There is no joining of two trees, and there are no shapes such as segments or circles.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
