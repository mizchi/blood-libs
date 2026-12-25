# murmur3

The 32-bit version of MurmurHash3 and its 128-bit version for x64.

A port of the Rust crate [`murmur3`](https://crates.io/crates/murmur3) 0.6.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@murmur3-v0.1.0 --path pkgs/murmur3
```

```blood
murmur3.hash32(b"hello") // => 0x248BFA47
```

## Differences from the crate

There is no 128-bit version for x86.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
