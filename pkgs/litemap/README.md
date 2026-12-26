# litemap

A map kept as one sorted `Vec`. It is small, quick to read and quick to build from keys that come in order. Adding a key in the middle moves everything behind it, so use `std.BTreeMap` for large maps that change.

A port of the Rust crate [`litemap`](https://crates.io/crates/litemap) 0.8.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@litemap-v0.1.0 --path pkgs/litemap
```

```blood
let m: litemap.LiteMap<str, u64> = litemap.LiteMap.from_vec([("pear", 3), ("apple", 1), ("fig", 2)])
let _ = m.insert("cherry", 4)
assert m.get_view("fig") is .Some(2)
assert m.append("quince", 5) is .None
[x.0.clone() for x in m.view_of()] // => ["apple", "cherry", "fig", "pear", "quince"]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Collect 5,000 pairs in any order | `litemap` 0.8.3 | 0.79 |
| `get` | Look up 5,000 keys in a map of 5,000 | `litemap` 0.8.3 | 0.75 |
| `insert` | Insert 1,000 pairs one by one | `litemap` 0.8.3 | 0.48 |
<!-- /speed -->

## Differences from the crate

- The storage is always a `Vec`. There is no choice of another one, and no map in a constant slice: a `const` `Map` does that.
- `place` tells where a key is or would go, in place of `find_index`. There is no entry API: use `edit`, or `place` and `view_of`.
- Of several pairs with the same key in `from_vec` and `extend`, the last one stays, as in the crate.

## Licence

MIT and Unicode-3.0. The copyright notice of the original is in [LICENSE](LICENSE).
