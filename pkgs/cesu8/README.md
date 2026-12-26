# cesu8

CESU-8, and the modified UTF-8 that Java class files and JNI use.

A port of the Rust crate [`cesu8`](https://crates.io/crates/cesu8) 1.1.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@cesu8-v0.1.0 --path pkgs/cesu8
```

```blood
cesu8.encode("\0é", true) // => [0xc0, 0x80, 0xc3, 0xa9]
cesu8.decode([0xed, 0xa0, 0x81, 0xed, 0xb0, 0x81])? // => "\u{10401}"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 0.91 |
| `encode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 1.77 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
