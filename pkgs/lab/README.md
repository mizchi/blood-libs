# lab

How different two colours look (CIEDE2000, CIE94, CMC and CIE76), and conversion between L\*a\*b\*, LCh and XYZ.

A port of the Rust crate [`deltae`](https://crates.io/crates/deltae) 0.3.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@lab-v0.1.0 --path pkgs/lab
```

```blood
let (pink, blue) = (lab.Lab { l: 50.0, a: 2.5, b: 0.0 }, lab.Lab { l: 50.0, a: 0.0, b: -2.5 })
assert (pink.difference(blue) - 4.3065).abs() < 0.0001
pink.difference(pink, .Cie76) // => 0.0
lab.Lab.of_xyz([0.9642, 1.0, 0.8251]).l // => 100.0
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `ciede2000` | 1,000 pairs of colours | `deltae` 0.3.2 | 0.61 |
<!-- /speed -->

## Differences from the crate

Computes in `f64`, not `f32`. The Rust version gets a sign wrong in CIEDE2000 when the hue decreases by more than 180 degrees, so the value is off,
and can return NaN from CIE94 or CMC for two colours that differ only in chroma. Both are corrected here. The white of XYZ can be changed with an argument.
There is no reading from strings, no range check and no rounding.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
