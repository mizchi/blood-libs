# complex

Complex numbers.

A port of the Rust crate [`num-complex`](https://crates.io/crates/num-complex) 0.4.6. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@complex-v0.1.0 --path pkgs/complex
```

```blood
let z = complex.parse("3+4i")?
z.norm() // => 5.0
"${z.mul(z)}" // => "-7.0+24.0i"
```

## Differences from the crate

`f64` only. At the ends of the range, `acosh` and `atanh` return infinity where the crate gives NaN.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
