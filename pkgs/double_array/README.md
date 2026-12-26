# double_array

A map from texts to numbers that also finds every key at the start of a text. It is built once and then only read. A look-up takes one step per byte, whatever the number of keys. This is what tokenisers use for their dictionaries.

A port of the Rust crate [`yada`](https://crates.io/crates/yada) 0.7.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@double_array-v0.1.0 --path pkgs/double_array
```

```blood
let d = double_array.DoubleArray.build([("to", 1), ("tok", 2), ("tokyo", 3)])?
assert d.get("tokyo") is .Some(3) && d.get("toky") is .None
[(p.value, p.len) for p in d.prefixes("tokyo station")] // => [(1, 2), (2, 3), (3, 5)]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Build a double array of 4,000 paths | `yada` 0.7.0 | 10.76 |
| `get` | Look up 4,000 paths | `yada` 0.7.0 | 0.99 |
| `prefixes` | Find the words at every place of 10 kB of text | `yada` 0.7.0 | 1.27 |
<!-- /speed -->

## Differences from the crate

- The bytes are the same as those of the crate, so either can read what the other wrote.
- `build` takes the keys in any order. It also takes an empty key and an empty list, which 0.7.0 refuses.
- Broken bytes give wrong answers. They never read outside the table.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
