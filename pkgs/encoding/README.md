# encoding

Reads and writes the 39 character encodings of the WHATWG standard.

A port of the Rust crate [`encoding_rs`](https://crates.io/crates/encoding_rs) 0.8.44. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@encoding-v0.1.0 --path pkgs/encoding
```

```blood
let sjis = encoding.for_label("shift_jis") ?? .Utf8
let bytes = encoding.encode("日本", sjis).bytes
bytes // => [0x93u8, 0xFA, 0x96, 0x7B]
encoding.decode(bytes, sjis).text // => "日本"
```

## Differences from the crate

The whole text is passed at once. There is no API for passing it in pieces.

## Licence

MIT and BSD-3-Clause. The copyright notice of the original is in [LICENSE](LICENSE).
