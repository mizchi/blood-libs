# cityhash

The 128-bit version of CityHash. Version 1.0.2, which ClickHouse uses, is available too.

A port of the Rust crate [`cityhash-rs`](https://crates.io/crates/cityhash-rs) 1.0.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@cityhash-v0.1.0 --path pkgs/cityhash
```

```blood
cityhash.hash128(b"hello", .V102) == cityhash.hash128(b"hello", .V102) // => true
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
