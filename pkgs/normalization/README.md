# normalization

NFC, NFD, NFKC and NFKD.

A port of the Rust crates [`icu_normalizer`](https://crates.io/crates/icu_normalizer) 2.4.0 and [`unicode-normalization`](https://crates.io/crates/unicode-normalization) 0.1.26. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@normalization-v0.1.0 --path pkgs/normalization
```

```blood
normalization.nfc("e\u{301}") // => "é"
normalization.nfkc("ﾊﾟ①") // => "パ1"
```

## Differences from the crates

The tables are Unicode 18 (the crates have 16 or 17). Only characters added in the newer versions give different results.

## Licence

MIT and Unicode-3.0. The copyright notices of the originals are in [LICENSE](LICENSE).
