# distr

Normal, gamma, Poisson and other distributions, and weighted choice.

A port of the Rust crate [`rand_distr`](https://crates.io/crates/rand_distr) 0.6.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@distr-v0.1.0 --path pkgs/distr
```

```blood
let r = rng.Pcg64Mcg.seeded(1)
let x = distr.normal(mut r, 0.0, 1.0)
x.abs() < 10.0 // => true
let dice = distr.Weighted.new([0.0, 1.0])
dice.pick(mut r) // => 1
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
