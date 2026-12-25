# Measuring PNG reading, writing and row filters

```sh
just png-test
just png-bench --threads 10
# to add a PNG of your own
just png-bench --threads 10 --input path/to/screenshot.png
```

[The measuring script](png.py) builds [Blood](png.blood), [MoonBit](png.mbt) and [libpng](png.c) as native code. Before measuring, each reads what the others wrote, and every RGBA byte is compared. For the 3 modes of Blood and for MoonBit, the IDAT is decompressed and the filter numbers and residuals are compared too. The time of every batch and the environment are saved in `dist/png-bench.json`.

Measured on an Apple M5 with Blood 0.0.22 (`--release --opt 3`, `BLOOD_THREADS=10`), moonc v1.0.0-rc3+59b6157b9 (native release), mizchi/image 0.5.0, mizchi/zlib 0.4.12 and libpng 1.6.59. The times are medians of 15 batches, per run. Making the input, starting up and file I/O are not measured. In Blood, the row filters run in parallel when writing.

"Tiles" are areas of a single colour, 32 pixels on a side. "Gradient" is a translucent synthetic image in which each component changes with the position. "Noise" is pseudorandom with a fixed seed. The 4 synthetic images were turned into PNG with MoonBit, and every implementation got the same files. The screenshot is `showcase.png`, an RGB8 image given with `--input` and used as it is. It is not included here. Writing starts from the same RGBA8 in every implementation.

## Before and after the change (ms)

Blood processed the same images in the order before, after, after, before, and the table gives the range of the two medians. Writing uses the default settings of each version, so it includes the change of compression level. The comparisons with other implementations below are separate measurements, so the numbers vary somewhat.

| Input | Reading, before | After | Writing, before | After |
| --- | ---: | ---: | ---: | ---: |
| 200×200 tiles | 0.021–0.022 | 0.021 | 0.290 | 0.198–0.211 |
| 1920×1080 tiles | 1.455–1.875 | 0.998–1.108 | 20.203–21.409 | 8.354–8.358 |
| 1920×1080 gradient | 8.158–8.681 | 4.566–4.621 | 15.474–15.695 | 8.102–8.147 |
| 512×512 noise | 2.164–2.174 | 2.007–2.107 | 0.326–0.360 | 0.314–0.325 |
| 1120×913 screenshot | 7.230–7.298 | 1.264–1.442 | 8.943–9.456 | 6.474–7.969 |

When reading, a run of RGBA rows with the Paeth filter is restored with SIMD, 4 rows at a time, each shifted by one pixel from the last. For RGB too, the 3 components are processed together, and stretches where the prediction equals the pixel right above and the residuals are zero are copied from the previous row. To reallocate less while decompressing, the limit on the buffer allocated first was raised from 1 MiB to 16 MiB.

## Reading (ms)

| Input | MoonBit | libpng | Blood |
| --- | ---: | ---: | ---: |
| 200×200 tiles | 0.247 | 0.117 | 0.024 |
| 1920×1080 tiles | 13.965 | 5.151 | 1.393 |
| 1920×1080 gradient | 15.881 | 9.849 | 4.293 |
| 512×512 noise | 4.799 | 2.280 | 1.938 |
| 1120×913 screenshot | 7.444 | 3.071 | 1.194 |

## Writing (ms)

`--standard` in Blood combines compression level 6, as before, with the new row filters. The default is level 5, and `--fast` is level 3. If the filtered data is 64 KiB or more, the latter two modes first try compressing the middle 8 KiB, and switch to level 6 for images judged hard to compress. See also [how that is decided, and the API](../pkgs/png/README.md#combining-the-png-part-of-image-with-pixelmatch).

| Input | MoonBit | libpng | Blood `--standard` | Blood default | Blood `--fast` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 200×200 tiles | 0.988 | 0.682 | 0.272 | 0.198 | 0.082 |
| 1920×1080 tiles | 50.305 | 37.226 | 17.717 | 8.144 | 0.742 |
| 1920×1080 gradient | 97.191 | 36.030 | 14.870 | 7.913 | 1.042 |
| 512×512 noise | 20.210 | 15.574 | 0.279 | 0.284 | 0.283 |
| 1120×913 screenshot | 32.394 | 20.838 | 9.327 | 6.327 | 1.222 |

## Output size (bytes)

| Input | MoonBit | libpng | Blood `--standard` | Blood default | Blood `--fast` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 200×200 tiles | 988 | 628 | 496 | 491 | 614 |
| 1920×1080 tiles | 30,330 | 10,802 | 9,868 | 9,831 | 10,729 |
| 1920×1080 gradient | 41,082 | 27,348 | 20,440 | 20,328 | 47,864 |
| 512×512 noise | 1,049,910 | 1,051,025 | 1,049,241 | 1,049,241 | 1,049,241 |
| 1120×913 screenshot | 134,953 | 138,388 | 120,440 | 121,282 | 136,013 |

All 3 modes restore to the same pixels. For all 5 images, the output of `--standard` was the same as before the change, byte for byte. With the default, the screenshot became 0.7% larger, and the 1080p tiles and gradient became slightly smaller. Compared with the default, `--fast` was about 9% larger for the 1080p tiles, about 12% larger for the screenshot, and 2.35 times the size for the gradient. For noise, the 3 modes give the same size and differ little in speed.

## Row filters of Blood alone (ms)

| Input | Scalar | SIMD | SIMD, 10 threads allowed |
| --- | ---: | ---: | ---: |
| 200×200 tiles | 0.822 | 0.004 | 0.012 |
| 1920×1080 tiles | 40.334 | 0.207 | 0.113 |
| 1920×1080 gradient | 63.890 | 1.552 | 0.372 |
| 512×512 noise | 12.136 | 0.165 | 0.064 |
| 1120×913 screenshot | 23.099 | 0.454 | 0.142 |

The SIMD and parallel versions skip scoring all 5 filters when a row is the same as the one before and its first pixel has a component that is not zero, because Up is then chosen. The scalar version always scores them, for comparison. For the 200×200 tiles, running in parallel cost more than it saved, and SIMD on a single thread was the fastest.
