# Comparing the ports with the MoonBit originals

`just test` runs the tests of the Blood side alone. `just ports-test` runs the tests of the ports as native code, and then [the comparison script](check.py) copies the MoonBit code in sibling directories to a temporary directory and runs it on the JS target. It needs Python 3, the `moon` command of MoonBit, and Node.js.

| Original, and where to put it | What is compared |
| --- | --- |
| [mizchi/ripple](https://github.com/mizchi/ripple) 0.1.4 · `../ripple` | The result and the run counts of 3 queries after each of 7 updates |
| [mizchi/pixelmatch](https://github.com/mizchi/pixelmatch-mbt) 0.6.2 · `../pixelmatch-mbt` | The number of differing pixels and every RGBA byte, for 6 kinds of images × 3 settings |
| [mizchi/parquet](https://github.com/mizchi/parquet-mbt) 0.2.3 · `../parquet-mbt` | 95 integer columns in the 6 Apache test files it includes, 16,050 values including NULLs |

You can compare just one of them, as in `python3 tests/ports/check.py parquet`. If the `duckdb` command is available, the output of Blood is read with DuckDB. The other way round, it compares 6,000 rows from each of the 4 files made by DuckDB with `PARQUET_VERSION` set to V1 and V2, and compression set to Snappy and Zstd.

The originals are licensed as follows: ripple under MIT, pixelmatch and parquet under [Apache-2.0](../../licenses/Apache-2.0.txt). The original algorithm of pixelmatch comes from [mapbox/pixelmatch](https://github.com/mapbox/pixelmatch). The features covered here were rewritten in Blood.
