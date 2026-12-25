# bzip2

Compresses and decompresses bzip2. The compressed output is the same as that of libbzip2, byte for byte.

A port of the Rust crate [`bzip2`](https://crates.io/crates/bzip2) 0.6.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bzip2-v0.1.0 --path pkgs/bzip2
```

```blood
let packed = bzip2.compress(b"hello hello hello", 9)
bzip2.decompress(packed, 1000)? // => b"hello hello hello"
```

## Differences from the crate

The randomized blocks of the 1990s are not read. Extra data at the end is an error.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
