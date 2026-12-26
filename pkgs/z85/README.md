# z85

The Base85 of ZeroMQ.

A port of the Rust crate [`z85`](https://crates.io/crates/z85) 3.0.7. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@z85-v0.1.1 --path pkgs/z85
```

```blood
z85.encode([0x86u8, 0x4F, 0xD2, 0x6F, 0xB5, 0x59, 0xF7, 0x5B]) // => "HelloWorld"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 80 KiB of text | `z85` 3.0.7 | 1.27 |
| `encode` | 64 KiB | `z85` 3.0.7 | 0.96 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
