# gcm_siv

Authenticated encryption that holds up better when a nonce is reused (RFC 8452).

A port of the Rust crate [`aes-gcm-siv`](https://crates.io/crates/aes-gcm-siv) 0.12.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@gcm_siv-v0.1.0 --path pkgs/gcm_siv
```

```blood
let key = [3u8; 32]
let sealed = gcm_siv.seal(key, [0u8; 12], b"", b"hello")?
gcm_siv.open(key, [0u8; 12], b"", sealed)? // => b"hello"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
