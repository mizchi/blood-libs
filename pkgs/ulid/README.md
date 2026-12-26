# ulid

128-bit identifiers that sort by time.

A port of the Rust crate [`ulid`](https://crates.io/crates/ulid) 3.0.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ulid-v0.1.1 --path pkgs/ulid
```

```blood
let id = ulid.Ulid.new(1700000000000, (1, 2))
ulid.parse(id.to_str())?.millis() // => 1700000000000
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `format` | 1,000 identifiers | `ulid` 3.0.0 | 1.29 |
| `parse` | 1,000 identifiers | `ulid` 3.0.0 | 1.10 |
<!-- /speed -->

## Differences from the crate

Refuses strings that exceed 128 bits.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
