# gcm_siv

Authenticated encryption that holds up better when a nonce is reused (RFC 8452).

A port of the Rust crate [`aes-gcm-siv`](https://crates.io/crates/aes-gcm-siv) 0.12.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@gcm_siv-v0.1.0 --path pkgs/gcm_siv
```

```blood
let key = [3u8; 32]
let sealed = gcm_siv.seal(key, [0u8; 12], b"", b"hello")?
gcm_siv.open(key, [0u8; 12], b"", sealed)? // => b"hello"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `seal` | AES-256-GCM-SIV of 64 KiB | `aes-gcm-siv` 0.12.1 | 0.0013 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
