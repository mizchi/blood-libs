# half

16-bit floating point numbers (IEEE 754 binary16 and bfloat16).

A port of the Rust crate [`half`](https://crates.io/crates/half) 2.7.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@half-v0.1.1 --path pkgs/half
```

```blood
half.F16.from_f32(0.1).to_f64() // => 0.0999755859375
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `from_f32` | 10,000 numbers to binary16 | `half` 2.7.1 | 1.00 |
| `to_f32` | 10,000 numbers from binary16 | `half` 2.7.1 | 1.00 |
<!-- /speed -->

## Differences from the crate

Converting `f64` to `bf16` rounds correctly in one step (the crate rounds twice, so the last digit can be off).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
