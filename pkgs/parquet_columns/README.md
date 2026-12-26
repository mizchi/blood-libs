# parquet_columns

Reads and writes the integer columns of Apache Parquet files. A port of the MoonBit library [mizchi/parquet](https://github.com/mizchi/parquet-mbt) 0.2.3. It is not called `parquet` because Blood has an official package of that name, and a project cannot have both.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@parquet_columns-v0.1.0 --path pkgs/parquet_columns
```

```blood
let column = parquet_columns.IntColumn { name: "id", values: [.Some(1), .None, .Some(3)] }
let bytes = parquet_columns.encode([column])?
let file = parquet_columns.open(bytes.view_of())?
file.rows // => 3
file.integers("id")? // => [.Some(1), .None, .Some(3)]
```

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
- For [writing](parquet_writer.blood), pass `encode` integer columns with the same number of rows. `bits` in [the JSON example](../../examples/columns.json) is 32 or 64, and 64 if left out. A column that contains NULL becomes optional. The output is 1 row group with 1 page per column, uncompressed PLAIN.
- Only flat schemas are supported. Integer columns can be read even if there are string or floating point columns too. Nesting, repeated columns, restoring values other than integers, and other compression formats such as Gzip are not supported.

## Speed

With the original in MoonBit as 1, reading 100,000 rows of one column is 3.02 (Apple M5): above 1, the port is faster. [How it was measured](../../bench/PORTS.md#ripple-and-parquet).

## Licence

MIT. See [LICENSE](LICENSE).
