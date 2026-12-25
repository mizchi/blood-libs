# truncate

Cuts and pads text by display width.

A port of the Rust crate [`unicode-truncate`](https://crates.io/crates/unicode-truncate) 2.0.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@truncate-v0.1.0 --path pkgs/truncate
```

```blood
truncate.start("日本語", 5) // => "日本"
truncate.fit("ab", 5, .Right) // => "   ab"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `end` | 1,000 names to 12 columns | `unicode-truncate` 2.0.1 | 1.23 |
<!-- /speed -->

## Differences from the crate

Inputs that make the crate panic when cutting out the middle work here.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
