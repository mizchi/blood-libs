# pretty_hex

Shows bytes in hexadecimal with addresses and characters.

A port of the Rust crate [`pretty-hex`](https://crates.io/crates/pretty-hex) 0.5.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@pretty_hex-v0.1.0 --path pkgs/pretty_hex
```

```blood
let options = pretty_hex.Options { title: false, width: 8 }
pretty_hex.dump(b"Hello, world!", options) // => "0000:   48 65 6c 6c  6f 2c 20 77   Hello, w\n0008:   6f 72 6c 64  21            orld!"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `dump` | 16 KiB | `pretty-hex` 0.5.2 | 1.62 |
<!-- /speed -->

## Differences from the crate

The crate misjudges the address of the last line, so the width of the addresses is off where a digit is gained.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
