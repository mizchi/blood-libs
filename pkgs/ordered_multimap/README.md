# ordered_multimap

A map with several values for a key. It remembers the order in which the values were added, for each key and over all keys.

A port of the Rust crate [`ordered-multimap`](https://crates.io/crates/ordered-multimap) 0.7.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ordered_multimap-v0.1.0 --path pkgs/ordered_multimap
```

```blood
let m: ordered_multimap.OrderedMultimap<str, u64> = ordered_multimap.OrderedMultimap.new()
for (k, v) in [("a", 1u64), ("b", 2), ("a", 3)] { let _ = m.append(k.clone(), v) }
assert m.count("a") == 2 && m.get_view("a") is .Some(1)
assert m.insert("a", 9) == [1, 3]
let all: Vec<str> = []
m.for_each() { k, v => all.push("$k$v") }
all // => ["b2", "a9"]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Append 5,000 values under 1,000 keys | `ordered-multimap` 0.7.3 | 2.73 |
| `read` | All values of 1,000 keys, then of the whole map | `ordered-multimap` 0.7.3 | 1.40 |
| `remove` | Build, then remove 500 keys | `ordered-multimap` 0.7.3 | 2.03 |
<!-- /speed -->

## Differences from the crate

- `retain` of 0.7.3 panics when it removes several values in a row under one key. The port does not.
- Values are visited with a closure (`for_each`, `for_each_of`, `for_each_key`), not with an iterator.
- `insert` replaces all values of the key and puts the new one last, as in the crate. `insert` and `remove` return the values that were taken out as a `Vec`.
- There is no entry API, and no choice of the hash function.
- Keys are stored twice, so the key type needs `Clone` where keys are added.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
