# salsa20

Salsa20, XSalsa20 and the secretbox of NaCl.

A port of the Rust crates [`salsa20`](https://crates.io/crates/salsa20) 0.11.0 and [`crypto_secretbox`](https://crates.io/crates/crypto_secretbox) 0.1.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@salsa20-v0.1.1 --path pkgs/salsa20
```

```blood
let key = [3u8; 32]
let sealed = salsa20.seal(key, [0u8; 24], b"hello")?
sealed.len() // => 21
salsa20.open(key, [0u8; 24], sealed)? // => b"hello"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `secretbox` | XSalsa20-Poly1305 of 64 KiB | `crypto_secretbox` 0.1.1 | 2.38 |
| `stream` | 64 KiB | `salsa20` 0.11.0 | 3.16 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
