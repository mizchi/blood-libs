# cobs

Turns bytes into bytes without zeros. Used to delimit packets on a serial line.

A port of the Rust crate [`cobs`](https://crates.io/crates/cobs) 0.5.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@cobs-v0.1.0 --path pkgs/cobs
```

```blood
cobs.encode([1u8, 0, 2]) // => [2u8, 1, 2, 2]
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
