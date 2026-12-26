# crc

CRCs from 3 to 64 bits wide. Pick one by its catalogue name or by its polynomial.

A port of the Rust crate [`crc`](https://crates.io/crates/crc) 3.4.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@crc-v0.1.1 --path pkgs/crc
```

```blood
crc.Crc.named("CRC-16/ARC").checksum(b"123456789") // => 0xBB3D
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `16` | CRC-16/XMODEM of 64 KiB | `crc` 3.4.0 | 4.35 |
| `32` | CRC-32/ISO-HDLC of 64 KiB | `crc` 3.4.0 | 4.07 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
