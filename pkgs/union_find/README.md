# union_find

A disjoint-set structure with a value for each set. You can merge as an experiment and go back to a snapshot if it does not work out.

A port of the Rust crate [`ena`](https://crates.io/crates/ena) 0.14.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@union_find-v0.1.0 --path pkgs/union_find
```

```blood
let u: union_find.UnionFind<u64> = union_find.UnionFind.new()
let (a, b) = (u.add(3), u.add(4))
let before = u.snapshot()
u.union(a, b) { x, y => x + y }
assert u.same(a, b) && u.value(b) == 7
u.rollback(move before)
u.same(a, b) // => false
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `union` | 10,000 unions of 10,000 keys, then find each | `ena` 0.14.4 | 1.11 |
<!-- /speed -->

## Differences from the crate

How to combine values is passed as a closure, not as a trait.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
