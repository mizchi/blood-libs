# permutation

The order that sorts a list, kept apart from the list. It can be applied to other lists of the same length, undone and combined.

A port of the Rust crate [`permutation`](https://crates.io/crates/permutation) 0.4.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@permutation-v0.1.0 --path pkgs/permutation
```

```blood
let (names, ages) = (["carol", "alice", "bob"], [31u64, 25, 47])
let order = permutation.sort(names)
assert order.apply(names) == ["alice", "bob", "carol"]
order.apply(ages) // => [25, 47, 31]
```

`sort_by_key` and `sort_by` sort by a part of each element, and `sort_keys` sorts elements that are not in one slice. `apply_in_place` moves the elements and does not copy them.

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `apply` | Move 5,000 numbers to an order and back | `permutation` 0.4.1 | 1.34 |
| `sort` | The order that sorts 5,000 numbers | `permutation` 0.4.1 | 1.24 |
<!-- /speed -->

## Differences from the crate

- `oneline(places)` is `Permutation.from_places`, and `oneline(sources).inverse()` is `Permutation.from_sources`. Both return `.None` for a list that is no permutation, where the crate has a separate `valid`.
- `source` is `apply_inv_idx`, `place` is `apply_idx`, `undo` is `apply_inv_slice`, and `a.then(b)` is `&b * &a`.
- `source` always takes the same time. In the crate it searches the whole list after `inverse`, and `inverse` only sets a flag. Here `inverse` goes through the list once.
- All sorts keep equal elements in their order. There are no `sort_unstable` functions.
- `apply_in_place` does not need a `mut` permutation.
- A list can have at most 4,294,967,295 elements.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
