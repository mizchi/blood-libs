# cesu8

CESU-8, and the modified UTF-8 that Java class files and JNI use.

A port of the Rust crate [`cesu8`](https://crates.io/crates/cesu8) 1.1.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@cesu8-v0.1.0 --path pkgs/cesu8
```

```blood
cesu8.encode("\0é", true) // => [0xc0, 0x80, 0xc3, 0xa9]
cesu8.decode([0xed, 0xa0, 0x81, 0xed, 0xb0, 0x81])? // => "\u{10401}"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
