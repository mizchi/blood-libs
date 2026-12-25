# bip39

Turns random numbers into a list of English words.

A port of the Rust crate [`bip39`](https://crates.io/crates/bip39) 3.0.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bip39-v0.1.0 --path pkgs/bip39
```

```blood
bip39.encode([0u8; 16])?.ends_with("abandon about") // => true
```

## Differences from the crate

Only the English word list.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
