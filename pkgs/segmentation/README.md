# segmentation

Word and sentence boundaries. The standard library already has graphemes.

A port of the Rust crate [`unicode-segmentation`](https://crates.io/crates/unicode-segmentation) 1.14.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@segmentation-v0.1.0 --path pkgs/segmentation
```

```blood
segmentation.words("Can't stop, won't.") // => ["Can't", "stop", "won't"]
segmentation.split_sentences("Hi. It is 3.5 km.") // => ["Hi. ", "It is 3.5 km."]
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
