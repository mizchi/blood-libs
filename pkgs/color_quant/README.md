# color_quant

Reduces the colours of an image to 256 or fewer (NeuQuant).

A port of the Rust crate [`color_quant`](https://crates.io/crates/color_quant) 1.1.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@color_quant-v0.1.0 --path pkgs/color_quant
```

```blood
let pixels: Vec<u8> = []
for i in 0..4096 { for c in (if i % 2 == 0 { [250u8, 10, 10, 255] } else { [10u8, 10, 250, 255] }) { pixels.push(c) } }
let palette = color_quant.Palette.learn(pixels, 64, 1)
let index = palette.indices(pixels)
index[0] == index[2] && index[0] != index[1] // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `learn` | 256 colours for 128 x 128 pixels | `color_quant` 1.1.0 | 1.12 |
<!-- /speed -->

## Differences from the crate

The search always picks the nearest colour (the crate stops early based on green, and can pick one slightly further away).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
