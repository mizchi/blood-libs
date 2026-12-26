# bzip2

Compresses and decompresses bzip2. The compressed output is the same as that of libbzip2, byte for byte.

A port of the Rust crate [`bzip2`](https://crates.io/crates/bzip2) 0.6.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bzip2-v0.1.1 --path pkgs/bzip2
```

```blood
let packed = bzip2.compress(b"hello hello hello", 9)
bzip2.decompress(packed, 1000)? // => b"hello hello hello"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `compress` | 128 KiB of English text, level 9 | `bzip2` 0.6.1 | 1.29 |
| `decompress` | 128 KiB of English text | `bzip2` 0.6.1 | 1.08 |
<!-- /speed -->

## Differences from the crate

The randomized blocks of the 1990s are not read. Extra data at the end is an error.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
