# json5

JSON for writing by hand. Reads comments, unquoted keys, single quotes and trailing commas, and returns a `std.json.Value`.

A port of the Rust crate [`json5`](https://crates.io/crates/json5) 1.3.8. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@json5-v0.1.0 --path pkgs/json5
```

```blood
let v = json5.parse("{ port: 0x1F90, 'hosts': ['a', 'b',], ratio: .5, }")?
std.json.encode(v) // => "{\"port\":8080,\"hosts\":[\"a\",\"b\"],\"ratio\":0.5}"
json5.to_str(json5.parse("{'a-b': [1]}")?) // => "{\n  \"a-b\": [\n    1,\n  ],\n}"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 90 KiB with comments | `json5` 1.3.8 | 1.29 |
| `print` | 300 records | `json5` 1.3.8 | 2.92 |
<!-- /speed -->

## Differences from the crate

Nesting goes up to 128 levels (the crate has no limit, and deep input overflows the stack). Numbers are not turned into `f64`: their spelling is kept, in the form JSON uses. `NaN` and `Infinity` stay as names and become `null` when written as JSON.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
