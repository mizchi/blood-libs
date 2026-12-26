# png

Reads and writes PNG images, with SIMD and threads. A port of the PNG part of the MoonBit library [mizchi/image](https://mooncakes.io/docs/mizchi/image@0.5.0) 0.5.0.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@png-v0.1.0 --path pkgs/png --caps Scheduler
```

`--caps Scheduler` lets it use threads.

```blood
let image = png.Image { width: 2, height: 1, rgba: [255, 0, 0, 255, 0, 0, 255, 255] }
provide { std.tasks.PoolTasks } {
    let bytes = png.encode(image, .Parallel)?
    let back = png.decode(bytes.view_of())?
    (back.width, back.height) // => (2, 1)
    back.rgba == image.rgba // => true
}
```

## Combining the PNG part of image with pixelmatch

```sh
just png decode before.png > before.rgba
just png encode 1920 1080 before.rgba > roundtrip.png
just png encode 1920 1080 before.rgba --standard > level6.png
just png count before.png after.png
just png diff before.png after.png > diff.png
just png diff before.png after.png --fast > fast.png
just png-test
just png-bench --threads 10
```

[`png`](png.blood) is a port to Blood of the PNG part of [mizchi/image 0.5.0](https://mooncakes.io/docs/mizchi/image@0.5.0). The licence of the original is [Apache-2.0](../../licenses/Apache-2.0.txt).

- `decode(bytes)` reads a non-interlaced 8-bit PNG and returns an `Image` with the width, the height and a `Vec<u8>` of RGBA8. It supports grey, RGB, palette, grey with alpha, and RGBA. Palette indexes must be 8 bits. It handles `tRNS`, several IDAT chunks in a row, the CRC of every chunk and the zlib checksum. It does no colour management and does not play APNG frames.
- `encode(image, kernel)` writes an RGBA8 PNG. The input has 4 bytes per pixel, row by row from the top left. The width can be up to 1,048,576 and the number of pixels up to 67,108,864. The number of bytes to decompress is also limited, by the row length and height worked out from the header.
- `encode_with(image, kernel, mode)` lets you choose how to compress. `encode` and the CLI use `.Balanced` (level 5) by default, `--fast` is `.Fast` (level 3), and `--standard` is `.Standard` (level 6, as before). All are lossless, and give the same filter numbers and residuals for the same image. With `--fast` the file can be larger.
- `filter_rows(image, kernel)` returns the data before compression, with the filter number at the start of each row. `.Scalar`, `.Simd` and `.Parallel` all give the same result. Provide `std.tasks.Tasks` to `encode` and `filter_rows`. The CLI uses `PoolTasks` and `.Parallel`.
- `count` and `diff` in [the CLI](../../cli/png.blood) decompress both images, borrow the RGBA arrays and run pixelmatch with its defaults. The whole images are kept in memory. `count` does not allocate a difference image. If the sizes differ, the exit code is 2.

[The row filter](png_filter.blood) adds up the absolute values of the signed residuals of None, Sub, Up, Average and Paeth for each row. On a tie, the earlier one is chosen. [The SIMD version](png_simd.blood) scores all 5 for 16 bytes at a time and writes only the one chosen. If a row is the same as the one before and any of the 4 bytes of its first pixel is not zero, Up is sure to be chosen, so the scoring is skipped. What runs in parallel is the row filter when encoding, and each task can read the row of the original image just before its own.

Compression uses the standard `std.compress.deflate` of Blood. If the filtered data is 64 KiB or more, both the default and the fast mode first try compressing the middle 8 KiB at level 1. If 31/32 or more of the size is left, they switch to level 6, which can skip searching in parts that are hard to compress. The sample from the middle does not always represent the whole image.

When decoding, if 4 RGBA rows in a row use Paeth, they are processed together, each shifted by one pixel from the last. Where the left and upper left components are equal, Paeth predicts the value right above. In a stretch where that holds and the residuals are zero, the previous row can be copied 48 bytes at a time. The first allocation of the decompression buffer allows for the conversion to RGBA8 and is limited to 16 MiB. It grows as needed.

`just png-test` checks reading and writing against both the published MoonBit package and libpng. It needs Python 3.9 or later, `moon`, `cc`, `pkg-config` and the development files of libpng. See also [the measurements and output sizes](../../bench/PNG.md).

## Speed

With the other library as 1, and 10 threads for this package to use (Apple M5). Above 1, this package is faster.

| What is measured | mizchi/image (MoonBit) | libpng (C) |
| --- | ---: | ---: |
| Read | 2.5–10 | 1.2–4.9 |
| Write, by default | 5.0–71 | 3.3–55 |

[How it was measured](../../bench/PNG.md).

## Licence

MIT. See [LICENSE](LICENSE).
