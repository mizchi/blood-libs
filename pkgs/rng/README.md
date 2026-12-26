# rng

Random numbers that give the same sequence for the same seed. The values are the same as in Rust.

A port of the Rust crates [`rand_pcg`](https://crates.io/crates/rand_pcg) 0.10.3, [`rand_xorshift`](https://crates.io/crates/rand_xorshift) 0.5.0 and [`rand_xoshiro`](https://crates.io/crates/rand_xoshiro) 0.8.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@rng-v0.1.1 --path pkgs/rng
```

```blood
let r = rng.Pcg32.new(42, 54)
r.next_u32() // => 0xA15C02B7
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `pcg64` | 10,000 numbers | `rand_pcg` 0.10.3 | 1.01 |
| `xoshiro256` | 10,000 numbers | `rand_xoshiro` 0.8.2 | 1.01 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
