# stats

The density, cumulative probability, quantiles, mean and variance of 22 distributions (normal, gamma, beta, t, F, binomial, Poisson and others), and the gamma, beta and error functions with their inverses.

A port of the Rust crate [`statrs`](https://crates.io/crates/statrs) 0.19.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@stats-v0.1.1 --path pkgs/stats
```

```blood
let height = stats.Distribution.Normal { mean: 170.0, deviation: 8.0 }
assert (height.survival(186.0) - 0.0227501319481792).abs() < 0.000000000000001
let coins = stats.Distribution.Binomial { n: 10, p: 0.5 }
coins.quantile(0.5) // => 5.0
stats.gamma(5.0) // => 24.0
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `gamma_p` | 1,000 values | `statrs` 0.19.1 | 1.00 |
| `normal_cdf` | 2,000 values | `statrs` 0.19.1 | 0.55 |
| `student_quantile` | 200 values | `statrs` 0.19.1 | 1.15 |
<!-- /speed -->

## Differences from the crate

Distributions are one enum. Unsuitable arguments give NaN, not an error. Densities for large shape values (infinite or NaN in the Rust version) and
quantiles found by searching (more than 10% off at times in the Rust version) are more accurate here. The geometric distribution is the number of failures before the first success, 1 less than in the Rust version.
The gamma distribution takes a scale, not a rate. Random numbers are in `distr`. There are no multivariate or empirical distributions and no kernel density estimation.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
