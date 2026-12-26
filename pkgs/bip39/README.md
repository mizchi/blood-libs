# bip39

Turns random numbers into a list of English words.

A port of the Rust crate [`bip39`](https://crates.io/crates/bip39) 3.0.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bip39-v0.1.1 --path pkgs/bip39
```

```blood
bip39.encode([0u8; 16])?.ends_with("abandon about") // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `encode` | 200 phrases of 24 words | `bip39` 3.0.0 | 1.93 |
| `seed` | One seed, 2,048 rounds of HMAC-SHA-512 | `bip39` 3.0.0 | 1.17 |
<!-- /speed -->

## Differences from the crate

Only the English word list.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
