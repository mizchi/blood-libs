# distr

Normal, gamma, Poisson and other distributions, and weighted choice.

A port of the Rust crate [`rand_distr`](https://crates.io/crates/rand_distr) 0.6.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@distr-v0.1.0 --path pkgs/distr
```

```blood
let r = rng.Pcg64Mcg.seeded(1)
let x = distr.normal(mut r, 0.0, 1.0)
x.abs() < 10.0 // => true
let dice = distr.Weighted.new([0.0, 1.0])
dice.pick(mut r) // => 1
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `gamma` | 10,000 numbers | `rand_distr` 0.6.0 | 0.80 |
| `normal` | 10,000 numbers | `rand_distr` 0.6.0 | 0.55 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
