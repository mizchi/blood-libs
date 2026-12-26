# cobs

Turns bytes into bytes without zeros. Used to delimit packets on a serial line.

A port of the Rust crate [`cobs`](https://crates.io/crates/cobs) 0.5.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@cobs-v0.1.1 --path pkgs/cobs
```

```blood
cobs.encode([1u8, 0, 2]) // => [2u8, 1, 2, 2]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 64 KiB | `cobs` 0.5.1 | 1.58 |
| `encode` | 64 KiB | `cobs` 0.5.1 | 4.92 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
