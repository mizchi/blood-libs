# segmentation

Word and sentence boundaries. The standard library already has graphemes.

A port of the Rust crate [`unicode-segmentation`](https://crates.io/crates/unicode-segmentation) 1.14.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@segmentation-v0.1.1 --path pkgs/segmentation
```

```blood
segmentation.words("Can't stop, won't.") // => ["Can't", "stop", "won't"]
segmentation.split_sentences("Hi. It is 3.5 km.") // => ["Hi. ", "It is 3.5 km."]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `sentences` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 1.48 |
| `words` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 1.63 |
| `words_ascii` | 64 KiB of ASCII text | `unicode-segmentation` 1.14.0 | 0.97 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
