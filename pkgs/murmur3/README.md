# murmur3

The 32-bit version of MurmurHash3 and its 128-bit version for x64.

A port of the Rust crate [`murmur3`](https://crates.io/crates/murmur3) 0.6.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@murmur3-v0.1.0 --path pkgs/murmur3
```

```blood
murmur3.hash32(b"hello") // => 0x248BFA47
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `128` | 64 KiB | `murmur3` 0.6.1 | 0.99 |
| `32` | 64 KiB | `murmur3` 0.6.1 | 1.00 |
<!-- /speed -->

## Differences from the crate

There is no 128-bit version for x86.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
