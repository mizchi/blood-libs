# approx

Whether two floating point numbers are about equal.

A port of the Rust crates [`approx`](https://crates.io/crates/approx) 0.5.1 and [`float-cmp`](https://crates.io/crates/float-cmp) 0.10.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@approx-v0.1.1 --path pkgs/approx
```

```blood
approx.near(0.1 + 0.2, 0.3, approx.F64) // => true
approx.near(1.0, 1.001, approx.F64) // => false
approx.steps(1.0, 1.0000000000000002) // => 1
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `near` | Compare 5,000 pairs | `approx` 0.5.1 | 1.20 |
<!-- /speed -->

## Licence

MIT and Apache-2.0. The copyright notices of the originals are in [LICENSE](LICENSE).
