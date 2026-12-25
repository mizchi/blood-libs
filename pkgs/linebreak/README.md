# linebreak

Where a line may be broken (UAX #14).

A port of the Rust crate [`unicode-linebreak`](https://crates.io/crates/unicode-linebreak) 0.1.5. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@linebreak-v0.1.0 --path pkgs/linebreak
```

```blood
[b.at for b in linebreak.linebreaks("a b\n今日")] // => [2, 4, 7, 10]
```

## Differences from the crate

Thai, Lao, Khmer and Burmese are not broken inside words, because there is no dictionary.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
