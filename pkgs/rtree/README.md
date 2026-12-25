# rtree

An R*-tree. Out of many boxes or points, it quickly finds those that overlap, lie inside, or are near. In two and three dimensions.

A port of the Rust crate [`rstar`](https://crates.io/crates/rstar) 0.14.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@rtree-v0.1.0 --path pkgs/rtree
```

```blood
let towns: rtree.RTree<[f64; 2], str> = rtree.RTree.new()
let _ = towns.insert(rtree.Bounds.at([18.1, 59.3]), "Stockholm")
let _ = towns.insert(rtree.Bounds.at([12.6, 55.7]), "Copenhagen")
let (id, _) = towns.nearest([11.0, 57.0])[0]
assert towns.value(id) is .Some("Copenhagen")
```

## Differences from the crate

Items are referred to by number, also for removal. There is no joining of two trees, and there are no shapes such as segments or circles.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
