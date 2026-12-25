# Trying MoonBit libraries in Blood

All 4 run on Blood 0.0.22. MoonBit, libpng and DuckDB are not needed at run time: they are only used to compare with the original packages.

## Seeing how much ripple recomputes

`just ripple` updates the inputs 7 times. [The demo](ripple_demo.blood) picks one of a left and a right input (Pick), divides it by 10 into an integer (Decade), and multiplies that by 10 (Total). The first column of the CSV is the result, and the others are how many times each query has run so far.

```csv
value,pick,decade,total
10,1,1,1
10,1,1,1
10,2,2,1
20,3,3,2
20,4,4,2
20,4,4,2
30,5,5,3
```

The third update changes the left input from 10 to 11. Decade is recomputed but is still 1, so Total does not run again. The fifth switches to the right input, so updating the left one in the sixth runs no query at all.

For the `Database<K, V>` of [`playground.ripple`](ripple.blood), the key type implements `Query<V>`. `set` updates an input and `fetch` gets a result. Each `get` and `fetch` called inside `compute` is checked the next time. The value of a query must depend only on the inputs and child queries it reads. Writing during a computation returns `WriteDuringQuery`, and a circular reference returns `Cycle`.

One database has a single key type and a single value type. Of the original, these are not ported: fallback values for cycles, interning of values, gathering diagnostics, and skipping checks by durability.

## Comparing RGBA8 images with pixelmatch

```sh
just pixelmatch
just pixelmatch 640 480 a.rgba b.rgba
BLOOD_THREADS=4 just pixelmatch 640 480 a.rgba b.rgba
just pixelmatch 640 480 a.rgba b.rgba '{"threshold":0.05,"include_aa":true}' --diff > diff.rgba
```

The files hold R, G, B and A, 1 byte each, row by row from the top left. The input is width × height × 4 bytes. Normally it prints the number of pixels that differ, and with `--diff` it writes raw RGBA8 of the same size. Reading and writing PNG, correcting shifts and reporting on areas that differ are not included.

`Image.new` in [`playground.pixelmatch`](pixelmatch.blood) borrows its input. `count` skips rows that match and allocates no memory for a difference image. `diff` returns the number of pixels that differ, the number left out as anti-aliasing, and the output bytes. The default threshold is 0.1. Anti-aliasing is shown in yellow and differences in red. With `diff_mask` on, everything but the differences is transparent.

`count` and `diff` use [SIMD](pixelmatch_simd.blood) on a single thread. [`count_parallel` and `diff_parallel`](pixelmatch_parallel.blood) split the same computation by rows. The CLI calls the parallel versions when given files. When using them from Blood, provide `std.tasks.PoolTasks` at the entry point.

```blood
provide { std.tasks.PoolTasks } {
    let opts = playground.pixelmatch.Options { threshold: 0.1 }
    let changed = playground.pixelmatch.count_parallel(a, b, opts)?
    std.sys.Stdio.write_out("$changed\n")?
}
```

It runs on a single thread if the input has fewer than 65,536 pixels or only 1 row, or if the pool is 1 wide. The whole input is shared read-only, so the pixels needed to detect anti-aliasing can be read above and below the rows of a task as well. The outputs of the tasks do not overlap. See also [the results of `just ports-bench` and how they are measured](bench/PORTS.md).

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

[`playground.png`](png.blood) is a port to Blood of the PNG part of [mizchi/image 0.5.0](https://mooncakes.io/docs/mizchi/image@0.5.0). The licence of the original is [Apache-2.0](licenses/Apache-2.0.txt).

- `decode(bytes)` reads a non-interlaced 8-bit PNG and returns an `Image` with the width, the height and a `Vec<u8>` of RGBA8. It supports grey, RGB, palette, grey with alpha, and RGBA. Palette indexes must be 8 bits. It handles `tRNS`, several IDAT chunks in a row, the CRC of every chunk and the zlib checksum. It does no colour management and does not play APNG frames.
- `encode(image, kernel)` writes an RGBA8 PNG. The input has 4 bytes per pixel, row by row from the top left. The width can be up to 1,048,576 and the number of pixels up to 67,108,864. The number of bytes to decompress is also limited, by the row length and height worked out from the header.
- `encode_with(image, kernel, mode)` lets you choose how to compress. `encode` and the CLI use `.Balanced` (level 5) by default, `--fast` is `.Fast` (level 3), and `--standard` is `.Standard` (level 6, as before). All are lossless, and give the same filter numbers and residuals for the same image. With `--fast` the file can be larger.
- `filter_rows(image, kernel)` returns the data before compression, with the filter number at the start of each row. `.Scalar`, `.Simd` and `.Parallel` all give the same result. Provide `std.tasks.Tasks` to `encode` and `filter_rows`. The CLI uses `PoolTasks` and `.Parallel`.
- `count` and `diff` in [the CLI](png_cli.blood) decompress both images, borrow the RGBA arrays and run pixelmatch with its defaults. The whole images are kept in memory. `count` does not allocate a difference image. If the sizes differ, the exit code is 2.

[The row filter](png_filter.blood) adds up the absolute values of the signed residuals of None, Sub, Up, Average and Paeth for each row. On a tie, the earlier one is chosen. [The SIMD version](png_simd.blood) scores all 5 for 16 bytes at a time and writes only the one chosen. If a row is the same as the one before and any of the 4 bytes of its first pixel is not zero, Up is sure to be chosen, so the scoring is skipped. What runs in parallel is the row filter when encoding, and each task can read the row of the original image just before its own.

Compression uses the standard `std.compress.deflate` of Blood. If the filtered data is 64 KiB or more, both the default and the fast mode first try compressing the middle 8 KiB at level 1. If 31/32 or more of the size is left, they switch to level 6, which can skip searching in parts that are hard to compress. The sample from the middle does not always represent the whole image.

When decoding, if 4 RGBA rows in a row use Paeth, they are processed together, each shifted by one pixel from the last. Where the left and upper left components are equal, Paeth predicts the value right above. In a stretch where that holds and the residuals are zero, the previous row can be copied 48 bytes at a time. The first allocation of the decompression buffer allows for the conversion to RGBA8 and is limited to 16 MiB. It grows as needed.

`just png-test` checks reading and writing against both the published MoonBit package and libpng. It needs Python 3.9 or later, `moon`, `cc`, `pkg-config` and the development files of libpng. See also [the measurements and output sizes](bench/PNG.md).

## Reading and writing integer columns with parquet

```sh
sample=$(mktemp)
just parquet encode examples/columns.json > "$sample"
just parquet "$sample"             # number of rows, and metadata of the columns
just parquet "$sample" amount id   # print JSON, one column at a time
```

```jsonl
{"name":"amount","values":[-5,null,4294967296,0]}
{"name":"id","values":[1,2,3,4]}
```

- For [reading](parquet.blood), `open` borrows the bytes of the whole file and parses the footer. [`File.integers`](parquet_pages.blood) restores all row groups of the chosen column in order and returns a `Vec<Option<i64>>`. A `physical` of 1 is INT32 and 2 is INT64. Logical types are not converted. As in the original, blanks around column names and a trailing `:` are removed.
- [Restoring pages](parquet_encoding.blood) supports DataPage V1 and V2, uncompressed, Snappy and Zstd, and [PLAIN, dictionaries, the combination of RLE and bit packing, and DELTA_BINARY_PACKED](https://parquet.apache.org/docs/file-format/data-pages/encodings/). A page can have up to 16,777,216 values and 256 MiB after decompression. Zstd is decompressed with `std.compress.zstd` from the standard library of Blood.
- For [writing](parquet_writer.blood), pass `encode` integer columns with the same number of rows. `bits` in [the JSON example](examples/columns.json) is 32 or 64, and 64 if left out. A column that contains NULL becomes optional. The output is 1 row group with 1 page per column, uncompressed PLAIN.
- Only flat schemas are supported. Integer columns can be read even if there are string or floating point columns too. Nesting, repeated columns, restoring values other than integers, and other compression formats such as Gzip are not supported.

## Reproducing the comparison

`just test` runs the tests of the Blood side alone. `just ports-test` runs the tests of the ports as native code, and then [the comparison script](tests/ports/check.py) copies the MoonBit code in sibling directories to a temporary directory and runs it on the JS target. It needs Python 3, the `moon` command of MoonBit, and Node.js.

| Original, and where to put it | What is compared |
| --- | --- |
| [mizchi/ripple](https://github.com/mizchi/ripple) 0.1.4 · `../ripple` | The result and the run counts of 3 queries after each of 7 updates |
| [mizchi/pixelmatch](https://github.com/mizchi/pixelmatch-mbt) 0.6.2 · `../pixelmatch-mbt` | The number of differing pixels and every RGBA byte, for 6 kinds of images × 3 settings |
| [mizchi/parquet](https://github.com/mizchi/parquet-mbt) 0.2.3 · `../parquet-mbt` | 95 integer columns in the 6 Apache test files it includes, 16,050 values including NULLs |

You can compare just one of them, as in `python3 tests/ports/check.py parquet`. If the `duckdb` command is available, the output of Blood is read with DuckDB. The other way round, it compares 6,000 rows from each of the 4 files made by DuckDB with `PARQUET_VERSION` set to V1 and V2, and compression set to Snappy and Zstd.

The originals are licensed as follows: ripple under MIT, pixelmatch and parquet under [Apache-2.0](licenses/Apache-2.0.txt). The original algorithm of pixelmatch comes from [mapbox/pixelmatch](https://github.com/mapbox/pixelmatch). The features covered here were rewritten in Blood.
