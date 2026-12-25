# z85

The Base85 of ZeroMQ.

A port of the Rust crate [`z85`](https://crates.io/crates/z85) 3.0.7. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@z85-v0.1.0 --path pkgs/z85
```

```blood
z85.encode([0x86u8, 0x4F, 0xD2, 0x6F, 0xB5, 0x59, 0xF7, 0x5B]) // => "HelloWorld"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
