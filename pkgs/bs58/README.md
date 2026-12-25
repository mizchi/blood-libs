# bs58

Base58, and Base58Check with its checksum.

A port of the Rust crate [`bs58`](https://crates.io/crates/bs58) 0.5.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bs58-v0.1.0 --path pkgs/bs58
```

```blood
bs58.encode(b"Hello World!") // => "2NEpo7TZRRrLZSi2U"
bs58.decode(bs58.encode(b"abc"))? // => b"abc"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
