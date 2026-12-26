# unit_prefix

Prefixes such as `k` and `Mi`.

A port of the Rust crate [`unit-prefix`](https://crates.io/crates/unit-prefix) 0.5.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@unit_prefix-v0.1.0 --path pkgs/unit_prefix
```

```blood
let s = unit_prefix.binary(1536.0)
s.symbol() // => "Ki"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decimal` | 10,000 numbers | `unit-prefix` 0.5.2 | 1.01 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
