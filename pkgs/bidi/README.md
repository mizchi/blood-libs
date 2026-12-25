# bidi

Reorders lines that mix in text written from right to left.

A port of the Rust crate [`unicode-bidi`](https://crates.io/crates/unicode-bidi) 0.3.18. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bidi-v0.1.0 --path pkgs/bidi
```

```blood
let text = "abc אבג 123"
bidi.analyze(text, .None).reorder_line(text, 0, text.len()) // => "abc 123 גבא"
```

## Differences from the crate

Whitespace at the end of a line goes back to the direction of the paragraph (rule L1 of UAX #9).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
