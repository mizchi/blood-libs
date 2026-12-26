# complex

Complex numbers.

A port of the Rust crate [`num-complex`](https://crates.io/crates/num-complex) 0.4.6. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@complex-v0.1.1 --path pkgs/complex
```

```blood
let z = complex.parse("3+4i")?
z.norm() // => 5.0
"${z.mul(z)}" // => "-7.0+24.0i"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `arithmetic` | 10,000 steps of z * w + c, then a division | `num-complex` 0.4.6 | 1.01 |
| `exp` | exp and ln of 1,000 numbers | `num-complex` 0.4.6 | 0.92 |
<!-- /speed -->

## Differences from the crate

`f64` only. At the ends of the range, `acosh` and `atanh` return infinity where the crate gives NaN.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
