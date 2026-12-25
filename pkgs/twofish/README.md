# twofish

Twofish. Keys are 16, 24 or 32 bytes.

A port of the Rust crate [`twofish`](https://crates.io/crates/twofish) 0.8.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@twofish-v0.1.0 --path pkgs/twofish
```

```blood
let key = twofish.Twofish.new(b"0123456789abcdef")?
let sealed = cipher.cbc_encrypt<twofish.Twofish>(key, [0u8; 16], b"hello")?
cipher.cbc_decrypt<twofish.Twofish>(key, [0u8; 16], sealed)? // => b"hello"
```

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
