# ripemd

RIPEMD-160.

A port of the Rust crate [`ripemd`](https://crates.io/crates/ripemd) 0.2.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ripemd-v0.1.0 --path pkgs/ripemd
```

```blood
std.enc.hex_str(ripemd.ripemd160(b"abc")) // => "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
