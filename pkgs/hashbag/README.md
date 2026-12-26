# hashbag

A set that counts how often each element is in it.

A port of the Rust crate [`hashbag`](https://crates.io/crates/hashbag) 0.1.13. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@hashbag-v0.1.0 --path pkgs/hashbag
```

```blood
let bag: hashbag.HashBag<str> = hashbag.HashBag.from_vec(["to", "be", "or", "not", "to", "be"])
assert bag.len() == 6 && bag.distinct() == 4 && bag.count("to") == 2
assert bag.remove("to") == 2
let more = bag.difference(hashbag.HashBag.from_vec(["be", "or"]))
more.count("be") // => 1
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `count` | Count 10,000 numbers of 1,000 kinds | `hashbag` 0.1.13 | 2.05 |
| `difference` | What one bag of 5,000 has more than another | `hashbag` 0.1.13 | 2.60 |
<!-- /speed -->

## Differences from the crate

- `difference`, `not_in` and `join` do the work of the iterators with the same names in the crate. `join` calls a closure with the element and both counts, and covers `outer_join`.
- `retain` takes a closure that returns how many of an element to keep, as in the crate.
- Elements come in the order in which they were first added, until one is removed.
- There is no choice of the hash function.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
