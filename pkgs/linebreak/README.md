# linebreak

Where a line may be broken (UAX #14).

A port of the Rust crate [`unicode-linebreak`](https://crates.io/crates/unicode-linebreak) 0.1.5. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@linebreak-v0.1.1 --path pkgs/linebreak
```

```blood
[b.at for b in linebreak.linebreaks("a b\n今日")] // => [2, 4, 7, 10]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `find` | 64 KiB of English text | `icu_segmenter` 2.4.0 | 1.90 |
<!-- /speed -->

## Differences from the crate

Thai, Lao, Khmer and Burmese are not broken inside words, because there is no dictionary.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
