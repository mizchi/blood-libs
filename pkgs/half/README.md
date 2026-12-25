# half

16-bit floating point numbers (IEEE 754 binary16 and bfloat16).

A port of the Rust crate [`half`](https://crates.io/crates/half) 2.7.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@half-v0.1.0 --path pkgs/half
```

```blood
half.F16.from_f32(0.1).to_f64() // => 0.0999755859375
```

## Differences from the crate

Converting `f64` to `bf16` rounds correctly in one step (the crate rounds twice, so the last digit can be off).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
