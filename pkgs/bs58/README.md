# bs58

Base58, and Base58Check with its checksum.

A port of the Rust crate [`bs58`](https://crates.io/crates/bs58) 0.5.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bs58-v0.1.0 --path pkgs/bs58
```

```blood
bs58.encode(b"Hello World!") // => "2NEpo7TZRRrLZSi2U"
bs58.decode(bs58.encode(b"abc"))? // => b"abc"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 2.78 |
| `encode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 1.87 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
