# crc

CRCs from 3 to 64 bits wide. Pick one by its catalogue name or by its polynomial.

A port of the Rust crate [`crc`](https://crates.io/crates/crc) 3.4.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@crc-v0.1.0 --path pkgs/crc
```

```blood
crc.Crc.named("CRC-16/ARC").checksum(b"123456789") // => 0xBB3D
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
