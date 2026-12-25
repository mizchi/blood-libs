# truncate

Cuts and pads text by display width.

A port of the Rust crate [`unicode-truncate`](https://crates.io/crates/unicode-truncate) 2.0.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@truncate-v0.1.0 --path pkgs/truncate
```

```blood
truncate.start("日本語", 5) // => "日本"
truncate.fit("ab", 5, .Right) // => "   ab"
```

## Differences from the crate

Inputs that make the crate panic when cutting out the middle work here.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
