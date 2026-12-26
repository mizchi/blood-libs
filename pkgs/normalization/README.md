# normalization

NFC, NFD, NFKC and NFKD.

A port of the Rust crates [`icu_normalizer`](https://crates.io/crates/icu_normalizer) 2.4.0 and [`unicode-normalization`](https://crates.io/crates/unicode-normalization) 0.1.26. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@normalization-v0.1.1 --path pkgs/normalization
```

```blood
normalization.nfc("e\u{301}") // => "é"
normalization.nfkc("ﾊﾟ①") // => "パ1"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `nfc` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 1.83 |
| `nfd` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 1.30 |
| `nfkc_ascii` | 64 KiB of ASCII text | `unicode-normalization` 0.1.26 | 4.26 |
<!-- /speed -->

## Differences from the crates

The tables are Unicode 18 (the crates have 16 or 17). Only characters added in the newer versions give different results.

## Licence

MIT and Unicode-3.0. The copyright notices of the originals are in [LICENSE](LICENSE).
