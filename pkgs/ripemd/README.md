# ripemd

RIPEMD-160.

A port of the Rust crate [`ripemd`](https://crates.io/crates/ripemd) 0.2.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ripemd-v0.1.0 --path pkgs/ripemd
```

```blood
std.enc.hex_str(ripemd.ripemd160(b"abc")) // => "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `hash` | RIPEMD-160 of 64 KiB | `ripemd` 0.2.0 | 0.70 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
