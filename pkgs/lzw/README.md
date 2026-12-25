# lzw

The LZW compression of GIF and TIFF.

A port of the Rust crate [`weezl`](https://crates.io/crates/weezl) 0.1.12. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@lzw-v0.1.0 --path pkgs/lzw
```

```blood
let packed = lzw.encode(b"aaaaaaaaaa", lzw.TIFF)?
lzw.decode(packed, lzw.TIFF, 100)? // => b"aaaaaaaaaa"
```

## Differences from the crate

The crate drops the 17th branch when compressing, so its output is slightly longer. Each side can read the other's output.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
