# fax

Reads and writes the black and white images of fax machines (CCITT Group 3 and Group 4).

A port of the Rust crate [`fax`](https://crates.io/crates/fax) 0.2.7. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@fax-v0.1.1 --path pkgs/fax
```

```blood
let pixels: [u8] = [0b00011000, 0b00111100, 0b00111100, 0b00011000]
let packed = fax.encode_g4(pixels, 8)
std.text.to_hex(packed) // => "31d3f6a0020020"
fax.decode_g4(packed, 8, 100)? == pixels // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 2.52 |
| `encode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 2.20 |
<!-- /speed -->

## Differences from the crate

Takes and returns images packed at one bit per pixel, instead of the positions in each row where the colour changes. A row that does not fit the width, and an end mark in the middle of a row, are errors. It does not make a TIFF around Group 4 data (`tiff` reads those). Group 3 is one-dimensional rows only, as in the crate, and read only.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
