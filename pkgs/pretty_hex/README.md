# pretty_hex

Shows bytes in hexadecimal with addresses and characters.

A port of the Rust crate [`pretty-hex`](https://crates.io/crates/pretty-hex) 0.5.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@pretty_hex-v0.1.0 --path pkgs/pretty_hex
```

```blood
let options = pretty_hex.Options { title: false, width: 8 }
pretty_hex.dump(b"Hello, world!", options) // => "0000:   48 65 6c 6c  6f 2c 20 77   Hello, w\n0008:   6f 72 6c 64  21            orld!"
```

## Differences from the crate

The crate misjudges the address of the last line, so the width of the addresses is off where a digit is gained.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
