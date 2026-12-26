# bech32

Bech32, Bech32m and segwit addresses.

A port of the Rust crate [`bech32`](https://crates.io/crates/bech32) 0.12.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bech32-v0.1.1 --path pkgs/bech32
```

```blood
let a = bech32.decode_segwit("bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")?
a.version // => 0
a.program.len() // => 20
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 1.91 |
| `encode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 2.05 |
<!-- /speed -->

## Differences from the crate

Refuses data whose leftover bits are not 0.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
