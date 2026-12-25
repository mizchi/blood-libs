# lzw

The LZW compression of GIF and TIFF.

A port of the Rust crate [`weezl`](https://crates.io/crates/weezl) 0.1.12. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@lzw-v0.1.0 --path pkgs/lzw
```

```blood
let packed = lzw.encode(b"aaaaaaaaaa", lzw.TIFF)?
lzw.decode(packed, lzw.TIFF, 100)? // => b"aaaaaaaaaa"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 1.14 |
| `encode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 1.92 |
<!-- /speed -->

## Differences from the crate

The crate drops the 17th branch when compressing, so its output is slightly longer. Each side can read the other's output.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
