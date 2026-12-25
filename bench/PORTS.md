# Optimising and measuring the Blood ports

```sh
just ports-test
just ports-bench
just ports-bench --threads 4 --cases sparse edges dense
just ports-bench --moonbit
just ports-bench --moonbit-byte
```

[A Python script](ports.py) builds [the benchmark](ports.blood) with `blood build --release --opt 3`. By default it writes every sample to `dist/ports-bench.json` and shows medians and quartiles. The test input is generated inside the program.

## Comparison with the RGBA8 API of mizchi/pixelmatch

`just ports-bench --moonbit-byte` builds the working tree of `../pixelmatch-mbt` once and calls both `pixelmatch` and `pixelmatch_rgba`. Both APIs have the same skipping of rows and stretches, and the same way of leaving out anti-aliasing (AA) detection. `--moonbit` uses the same measuring program, so both commands need a checkout that has `pixelmatch_rgba`. No patch is applied for measuring. The samples are saved in `dist/pixelmatch-byte.json`.

The input is 6 pairs of synthetic 1920 × 1080 images. Making the images and converting the input to a Byte array are not measured. When a difference image is drawn, allocating the output array on every call is included. Before measuring, it is confirmed that both APIs and Blood agree on the number of differences and on all 8,294,400 RGBA bytes of each image.

These are medians of 30 samples in all, from two rounds of native release builds on an Apple M5, with the order reversed in the second. This measurement also included the executable of `aab5b0a`, from before the change, which agreed on the counts and on all the RGBA data for the same 6 pairs. The MoonBit versions that the ordinary command compares are the 2 current APIs.

**Counting the pixels that differ (ms)**

| Input | Old Image | Current Image | Current RGBA8 | Blood SIMD | Blood SIMD, 10 threads allowed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Identical | 3.439 | 0.750 | 0.178 | 0.155 | 0.065 |
| About 0.1% changed | 3.679 | 1.374 | 0.680 | 0.509 | 0.139 |
| All pixels inverted, no AA detection | 8.247 | 8.355 | 8.370 | 2.867 | 0.538 |
| Boundaries of stripes changed | 6.376 | 6.731 | 6.644 | 4.373 | 0.840 |
| All pixels inverted, with AA detection | 109.352 | 18.648 | 18.474 | 6.606 | 1.116 |
| All pixels inverted, some translucent | 198.286 | 23.865 | 23.318 | 8.857 | 1.755 |

**Making the difference image (ms)**

| Input | Old Image | Current Image | Current RGBA8 | Blood SIMD | Blood SIMD, 10 threads allowed |
| --- | ---: | ---: | ---: | ---: | ---: |
| About 0.1% changed | 16.811 | 6.717 | 5.551 | 2.427 | 0.532 |
| All pixels inverted, no AA detection | 11.716 | 12.749 | 12.859 | 3.143 | 0.642 |
| Boundaries of stripes changed | 19.268 | 11.575 | 11.154 | 5.752 | 1.157 |
| All pixels inverted, with AA detection | 112.715 | 23.932 | 22.982 | 6.767 | 1.258 |
| All pixels inverted, some translucent | 205.437 | 31.063 | 28.713 | 10.279 | 1.951 |

For counting with about 0.1% changed, the single-threaded SIMD version of Blood was 1.34 times as fast as MoonBit RGBA8, and 4.89 times with 10 threads allowed. When all pixels are inverted and no neighbouring pixels have the same colour, both MoonBit APIs can also skip most of the neighbourhood search for AA. RGBA8 was about 4% slower than the old version at counting the stripes, and about 10% slower at making the difference image when all pixels are inverted without AA detection.

## For reference: changing only the element type of the array

These are results from before this was adopted. Two temporary copies were made from `aab5b0a` of `mizchi/pixelmatch-mbt`, and [the patch for the Byte version](moonbit-byte.patch) was applied to one of them. The change of the C version to Byte that was tried here is not part of the current public API of MoonBit.

`Image.data` in MoonBit is changed from `FixedArray[Int32]` to `FixedArray[Byte]`, widened to integers when read for computing, and turned back into bytes when written. In the C version, the input pointers and the element width of `memcmp` are changed too. The YIQ computation, the threshold and the way of detecting AA are the same in both MoonBit versions. The pixel array of one 1920 × 1080 RGBA image goes from 31.64 MiB to 7.91 MiB.

Running natively on an Apple M5, each image was measured with MoonBit Int32, MoonBit Byte, Blood before optimisation, SIMD, and SIMD with parallel processing, in that order, and in the reverse order in the second round. The tables show medians of 30 samples each. Making images and file I/O are not measured, and making the difference image includes allocating the output. Before measuring, the counts and the 8,294,400 bytes of each difference image were compared between both MoonBit versions and Blood for all 6 pairs.

**Counting the pixels that differ (ms)**

| Input | MoonBit Int32 | MoonBit Byte | Blood before optimisation | Blood SIMD | Blood SIMD, 10 threads allowed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Identical | 3.428 | 3.639 | 0.158 | 0.160 | 0.073 |
| About 0.1% changed | 3.701 | 3.593 | 1.768 | 0.517 | 0.152 |
| All pixels inverted, no AA detection | 8.412 | 8.310 | 6.485 | 2.870 | 0.524 |
| Boundaries of stripes changed | 6.476 | 6.139 | 5.159 | 4.319 | 0.775 |
| All pixels inverted, with AA detection | 111.840 | 111.842 | 153.823 | 7.075 | 1.173 |
| All pixels inverted, some translucent | 237.728 | 222.092 | 190.423 | 9.993 | 1.847 |

**Making the difference image (ms)**

| Input | MoonBit Int32 | MoonBit Byte | Blood before optimisation | Blood SIMD | Blood SIMD, 10 threads allowed |
| --- | ---: | ---: | ---: | ---: | ---: |
| About 0.1% changed | 16.851 | 16.387 | 5.439 | 2.497 | 0.618 |
| All pixels inverted, no AA detection | 11.900 | 11.629 | 10.902 | 3.143 | 0.650 |
| Boundaries of stripes changed | 19.776 | 18.933 | 8.642 | 5.658 | 1.107 |
| All pixels inverted, with AA detection | 113.032 | 116.106 | 154.988 | 7.031 | 1.495 |
| All pixels inverted, some translucent | 222.029 | 237.319 | 192.257 | 10.879 | 2.057 |

The time the ordinary `pixelmatch` takes to count was about 93–106% of the Int32 version in the Byte version. The interquartile ranges overlap in several of the 6 cases, and making the pixel array a quarter of the size did not bring a consistent gain. With about 0.1% changed, Blood was 6.95 times as fast as the Byte version with SIMD on a single thread, and 23.68 times with 10 threads allowed.

When all pixels are inverted with AA detection, Blood before optimisation takes longer than the MoonBit Byte version. After optimisation, Blood skips the neighbourhood search in stretches where no neighbouring pixels have the same colour. That is especially effective for this input, so the difference in speed also includes a difference in algorithm.

**Counting with `pixelmatch_fast`, which calls the C implementation (ms)**

| Input | MoonBit Int32 | MoonBit Byte | Gain from Byte | Blood SIMD | Blood SIMD, 10 threads allowed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Identical | 0.750 | 0.177 | 4.23× | 0.160 | 0.073 |
| All pixels inverted, no AA detection | 6.851 | 6.681 | 1.03× | 2.870 | 0.524 |

For identical images, the C side can finish with a `memcmp` per row. The Byte version has a quarter of the bytes to compare, and the gap to Blood on a single thread shrank to about 1.11 times. When the colour difference of every pixel is computed, changing to Byte improved it by only about 2.5%. `pixelmatch_fast` was given √0.1 in both MoonBit versions, to correct for the difference in threshold described below.

## For reference: comparison with the native MoonBit versions before the change

`just ports-bench --moonbit` copies [the measuring code for MoonBit](ports.mbt) and the implementations in the sibling directories to a temporary directory, and builds them with `moon build --target native --release`. The results are saved in `dist/ports-moonbit.json`. It needs the `moon` command of MoonBit and a C compiler. `moonbitlang/x@0.5.9` is used to read the Parquet test data.

The machine is an Apple M5 (10 cores, 32 GiB, macOS 26.6.2), with Blood 0.0.22, moonc v1.0.0-rc3+59b6157b9 and Apple Clang 21.0.0 (`-O2`, the default of MoonBit native). The versions compared are `aab5b0a` of `../pixelmatch-mbt`, `a207cc5` of `../ripple` and `924dc88` of `../parquet-mbt`. File I/O, making the input and starting up are not included. It was measured twice with the order reversed, with 15 batches after 3 batches of warm-up each time, and the medians of the 30 samples are used.

### pixelmatch

For 6 pairs of synthetic 1920 × 1080 images, the number of differing pixels and a position-dependent checksum of the whole RGBA output are compared. The ordinary threshold is 0.1 in both. `pixelmatch` in MoonBit is given `None` for counting only, and a newly allocated output each time for drawing. The input has 32 bits per channel in MoonBit and 8 bits in Blood. The differences in the tables also include differences in memory use and in algorithm.

**Counting the pixels that differ (ms)**

| Input | MoonBit | Blood SIMD | Blood SIMD, 10 threads allowed | Ratio, single / parallel |
| --- | ---: | ---: | ---: | ---: |
| Identical | 3.506 | 0.165 | 0.062 | 21.18× / 56.14× |
| About 0.1% changed | 4.397 | 0.545 | 0.170 | 8.06× / 25.79× |
| All pixels inverted, no AA detection | 8.671 | 2.924 | 0.569 | 2.97× / 15.24× |
| Boundaries of stripes changed | 6.814 | 4.482 | 0.927 | 1.52× / 7.35× |
| All pixels inverted, with AA detection | 112.320 | 6.713 | 1.267 | 16.73× / 88.62× |
| All pixels inverted, some translucent | 206.098 | 9.817 | 1.648 | 20.99× / 125.05× |

**Making the difference image (ms)**

| Input | MoonBit | Blood SIMD | Blood SIMD, 10 threads allowed | Ratio, single / parallel |
| --- | ---: | ---: | ---: | ---: |
| About 0.1% changed | 17.898 | 2.451 | 0.585 | 7.30× / 30.58× |
| All pixels inverted, no AA detection | 12.455 | 3.318 | 0.755 | 3.75× / 16.51× |
| Boundaries of stripes changed | 20.896 | 5.964 | 1.226 | 3.50× / 17.04× |
| All pixels inverted, with AA detection | 116.294 | 6.993 | 1.355 | 16.63× / 85.83× |
| All pixels inverted, some translucent | 214.700 | 11.055 | 2.243 | 19.42× / 95.73× |

Counting was also measured with `pixelmatch_fast` of MoonBit, which calls the C implementation. The native version raises the threshold to the fourth power internally, so it was given √0.1 to match the square of 0.1 in the ordinary version. For opaque input where the counts agreed, identical images took 0.932 ms, and all pixels inverted without AA detection took 6.834 ms. For the latter, Blood was 2.34 times as fast on a single thread and 12.01 times with 10 threads allowed.

When all pixels are inverted with AA detection, and in the translucent input, no neighbouring pixels have the same colour, so Blood can skip almost all of the neighbourhood search. The ratios in these cases cannot be applied to ordinary screenshots.

### ripple and parquet

ripple repeats 1,024 times: update 1 input and get a query 2 levels deep. parquet reads, from memory, the same data made by Blood: PLAIN INT64 with 1 column of 100,000 rows, and restores the column, in which 1 row in 16 is NULL. MoonBit uses `read_bytes_columnar`, Blood uses `open` and `integers`, and both include parsing the footer.

| Work | MoonBit (µs) | Blood (µs) | Ratio |
| --- | ---: | ---: | ---: |
| ripple, 1,024 times | 121.70 | 19.44 | 6.26× |
| parquet, 100,000 rows | 828.40 | 274.08 | 3.02× |

## Comparing pixelmatch in Blood before and after optimisation

Measured on an Apple M5, 10 cores, 32 GiB, macOS 26.6.2, Blood 0.0.22. The images are 1920 × 1080 RGBA8. The tables show the median (ms) per pair of images in memory. File I/O and start-up time are left out, and the columns for the difference image include allocating the output buffer.

They were measured in this order and then in reverse: [Blood before optimisation](../pkgs/pixelmatch/pixelmatch_scalar.blood), [the SIMD version](../pkgs/pixelmatch/pixelmatch_simd.blood), and [the same work in parallel with a pool 10 wide](../pkgs/pixelmatch/pixelmatch_parallel.blood). Each time, `std.perf.Bencher` measured 15 batches after 3 batches of warm-up, and the figures come from 30 samples in all. The count is checked for every version. For input where the difference image is measured, the number left out as anti-aliasing and every RGBA byte are also compared before measuring.

### Only counting the pixels that differ

| Input | Original | SIMD, 1 thread | SIMD, 10 threads allowed | Ratio to the original |
| --- | ---: | ---: | ---: | ---: |
| Same image (equal) | 0.223 | 0.182 | 0.086 | 2.59× |
| 1 pixel in 997 changed (sparse) | 1.983 | 0.561 | 0.167 | 11.86× |
| RGB of all pixels inverted, no AA detection (dense) | 7.507 | 3.241 | 0.628 | 11.96× |
| Boundaries of stripes changed by 1 pixel (edges) | 5.580 | 4.634 | 1.038 | 5.38× |
| RGB of all pixels inverted, with AA detection (aa) | 165.058 | 7.149 | 1.271 | 129.88× |
| RGB inverted, with opacity that also varies by position (alpha) | 203.659 | 9.933 | 1.995 | 102.09× |

### Making the difference image too

| Input | Original | SIMD, 1 thread | SIMD, 10 threads allowed | Ratio to the original |
| --- | ---: | ---: | ---: | ---: |
| sparse | 6.349 | 2.672 | 0.666 | 9.53× |
| dense | 12.599 | 3.488 | 0.889 | 14.16× |
| edges | 9.939 | 6.140 | 1.532 | 6.49× |
| aa | 159.438 | 7.264 | 1.511 | 105.55× |
| alpha | 201.030 | 12.619 | 2.830 | 71.04× |

### What worked

- The YIQ colour difference, blending of translucent pixels and drawing of grey are computed for 4 pixels at a time with `simd<f64, 4>`. The threshold and the rounding match the original. The last 1–3 pixels of a row are handled one at a time. The code generated for the Apple M5 was confirmed to contain `fmul.2d`, `fadd.2d` and `fsub.2d`.
- When only counting, rows that match are skipped, and in rows with changes, stretches that match are skipped 64 pixels at a time. This helps when there are few differences.
- For a pixel to be judged AA, there have to be pixels of the same colour around the extreme pixels in both images. If 2 or more of 4 pixels are candidates for a difference, the rest of the stretch is widened by 2 pixels on every side and searched for places where the same RGBA is adjacent, horizontally, vertically and on both diagonals. If either image has no such place, AA detection can be skipped for the rest of the stretch.
- `aa` and `alpha` are synthetic data in which no neighbouring pixels have the same colour, so the skipping above is especially effective. The ratios above 100 include this effect. In `edges`, which has pixels of the same colour around the boundaries, the neighbourhood is searched as usual. The ratio for ordinary screenshots has not been measured.
- The tasks share the whole input, and the output is divided by rows. When only counting, the subtotals of the stretches are added up at the end. When drawing, an atomic addition is made only when a stretch has been scanned.

### Including CLI start-up and reading files

`1920 1080 a b` and `1920 1080 a s` were run with the binaries from before and after the change. `a` is the input above, and `b` and `s` are what it is compared with in `aa` and `sparse`. Both use the default options, and the results are 2,063,836 pixels and 2,072 pixels. hyperfine 2.0.0, `BLOOD_THREADS=10`, 3 warm-up runs, mean ± standard deviation of 16 runs each.

| Input | Before | After |
| --- | ---: | ---: |
| aa | 339.4 ± 160.7 ms | 7.8 ± 2.7 ms |
| sparse | 6.4 ± 1.7 ms | 5.4 ± 0.8 ms |

Measurements of the CLI vary a lot. In sparse especially, reading the files and starting the process take a large share, so the ratios in memory cannot be applied to the CLI.

## ripple and parquet

The same work was measured in turns with the binaries from before and after the change. The order before, after, after, before was repeated 4 times, and the table gives the median and interquartile range of 120 samples of each version. The ordinary `just ports-bench` measures only the current implementation of these 2.

| Work | Before (µs) | After (µs) |
| --- | ---: | ---: |
| ripple: update an input and get a query 2 levels deep, 1,024 times | 22.06 (21.59–24.03) | 20.03 (19.48–20.81) |
| parquet: restore 100,000 PLAIN INT64 values including NULLs | 413.70 (400.82–419.80) | 261.10 (257.24–272.86) |

[ripple](../pkgs/ripple/ripple.blood) looks up an existing key once, and compares and updates the value at the same position. [parquet](../pkgs/parquet_columns/parquet_pages.blood) restored a column in which 1 value in 16 is NULL, starting with the footer already parsed. Checking the page length, reserving the output capacity and writing the PLAIN values straight into `Option<i64>` brought the heap allocations per restore down from 18 to 2.
