# approx

Whether two floating point numbers are about equal.

A port of the Rust crates [`approx`](https://crates.io/crates/approx) 0.5.1 and [`float-cmp`](https://crates.io/crates/float-cmp) 0.10.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@approx-v0.1.0 --path pkgs/approx
```

```blood
approx.near(0.1 + 0.2, 0.3, approx.F64) // => true
approx.near(1.0, 1.001, approx.F64) // => false
approx.steps(1.0, 1.0000000000000002) // => 1
```

## Licence

MIT and Apache-2.0. The copyright notices of the originals are in [LICENSE](LICENSE).
