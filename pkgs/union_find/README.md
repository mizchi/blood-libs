# union_find

A disjoint-set structure with a value for each set. You can merge as an experiment and go back to a snapshot if it does not work out.

A port of the Rust crate [`ena`](https://crates.io/crates/ena) 0.14.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@union_find-v0.1.0 --path pkgs/union_find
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

## Differences from the crate

How to combine values is passed as a closure, not as a trait.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
