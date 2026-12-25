# cityhash

The 128-bit version of CityHash. Version 1.0.2, which ClickHouse uses, is available too.

A port of the Rust crate [`cityhash-rs`](https://crates.io/crates/cityhash-rs) 1.0.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@cityhash-v0.1.0 --path pkgs/cityhash
```

```blood
cityhash.hash128(b"hello", .V102) == cityhash.hash128(b"hello", .V102) // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `128` | 64 KiB, version 1.1.0 | `cityhash-rs` 1.0.1 | 0.80 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
