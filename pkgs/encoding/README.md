# encoding

Reads and writes the 39 character encodings of the WHATWG standard.

A port of the Rust crate [`encoding_rs`](https://crates.io/crates/encoding_rs) 0.8.44. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@encoding-v0.1.1 --path pkgs/encoding
```

```blood
let sjis = encoding.for_label("shift_jis") ?? .Utf8
let bytes = encoding.encode("日本", sjis).bytes
bytes // => [0x93u8, 0xFA, 0x96, 0x7B]
encoding.decode(bytes, sjis).text // => "日本"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `latin_decode` | 64 KiB of windows-1252 | `encoding_rs` 0.8.44 | 1.56 |
| `sjis_decode` | 48 KiB of Japanese in Shift_JIS | `encoding_rs` 0.8.44 | 1.12 |
| `sjis_encode` | 64 KiB of Japanese to Shift_JIS | `encoding_rs` 0.8.44 | 1.88 |
<!-- /speed -->

## Differences from the crate

The whole text is passed at once. There is no API for passing it in pieces.

## Licence

MIT and BSD-3-Clause. The copyright notice of the original is in [LICENSE](LICENSE).
