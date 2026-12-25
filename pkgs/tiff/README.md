# tiff

Reads TIFF and BigTIFF images. The table of values is read by `playground.ifd`.

A port of the Rust crate [`tiff`](https://crates.io/crates/tiff) 0.11.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@tiff-v0.1.0 --path pkgs/tiff
```

```blood
let data = std.enc.base64_decode_vec(b"SUkqAAgAAAAHAAABAwABAAAAAgAAAAEBAwABAAAAAQAAAAIBAwABAAAACAAAAAYBAwABAAAAAgAAABEBAwABAAAAYgAAABUBAwABAAAAAwAAABcBAwABAAAABgAAAAAAAAAHAAAAAAk=", .Standard)?
let file = tiff.read(move data)?
file.value(0, 259)? // => .None
let image = file.image(0, 1000)?
(image.width, image.color, image.bits) // => (2, .Rgb, 8)
image.samples // => [7, 0, 0, 0, 0, 9]
```

## Differences from the crate

Pixels of less than 8 bits, which the crate returns packed, and colours stored in planes come out as one number per sample, pixel by pixel. Palette images are turned into colours too (the crate refuses them). It reads integers of up to 16 bits in greyscale, RGB, palette and CMYK, compressed with PackBits, LZW, Deflate or CCITT Group 4. There is no JPEG, ZSTD or WebP compression, no floating point, no YCbCr or Lab, and no writing. If a tag appears twice, the first one counts, not the last.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
