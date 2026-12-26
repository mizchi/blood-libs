# bidi

Reorders lines that mix in text written from right to left.

A port of the Rust crate [`unicode-bidi`](https://crates.io/crates/unicode-bidi) 0.3.18. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bidi-v0.1.1 --path pkgs/bidi
```

```blood
let text = "abc אבג 123"
bidi.analyze(text, .None).reorder_line(text, 0, text.len()) // => "abc 123 גבא"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `levels` | 64 KiB of Hebrew, Arabic and English | `unicode-bidi` 0.3.18 | 1.64 |
<!-- /speed -->

## Differences from the crate

Whitespace at the end of a line goes back to the direction of the paragraph (rule L1 of UAX #9).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
