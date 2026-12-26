# twofish

Twofish. Keys are 16, 24 or 32 bytes.

A port of the Rust crate [`twofish`](https://crates.io/crates/twofish) 0.8.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@twofish-v0.1.1 --path pkgs/twofish
```

```blood
let key = twofish.Twofish.new(b"0123456789abcdef")?
let sealed = cipher.cbc_encrypt<twofish.Twofish>(key, [0u8; 16], b"hello")?
cipher.cbc_decrypt<twofish.Twofish>(key, [0u8; 16], sealed)? // => b"hello"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `cbc` | Twofish-256-CBC of 64 KiB | `twofish` 0.8.0 | 65.96 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
