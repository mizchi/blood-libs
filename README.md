# Blood Libs

My personal collection of libraries for [Blood](https://blood-lang.org/) 0.0.23. There are two kinds, chosen in different ways:

| | [My picks](#my-picks) | [Ports of the top crates](#ports-of-the-top-crates) |
|---|---|---|
| What is in it | 14 packages | 178 crates from crates.io, as 154 packages |
| How they were chosen | By hand: libraries I keep reaching for, and that seemed to suit Blood | By rank: from the most downloaded crates, those that Blood does not already cover |
| How they were made | Ported from my MoonBit libraries, or written here | Ported mechanically, going down the ranking |

[What it is like to use Blood](docs/using-blood.md) sums up what helped, what got in the way, how to design for the language and what makes it fast. [How to make Blood code fast](PERFORMANCE.md) covers what to measure, which work to move out of loops, and when to try `@inline(always)`. [Proposals for Blood itself](docs/upstream/README.md) holds the texts that are to be posted upstream.

- [Adding a package to your project](#adding-a-package-to-your-project)
- [My picks](#my-picks)
- [Ports of the top crates](#ports-of-the-top-crates)
- [Working on this repository](#working-on-this-repository)
- [Licence](#licence)

## Adding a package to your project

Every library of either kind is a package of its own in [`pkgs/`](pkgs), with a README that says how to use it, where it comes from and how fast it is next to the original. [One page](pkgs/README.md) lists the speed of those that can be compared with Rust.

To add one to your project, name its tag and its folder. The packages it needs from this repository come along.

```sh
blood pkg add github:mizchi/blood_libs@heck-v0.1.1 --path pkgs/heck
```

**Packages that depend on each other, directly or through another package, are released together with one version.** Blood does not accept two packages that bring the same dependency from different commits, even if its contents are the same. So when you use `css` and `html_parser`, for example, take the same version of both. All other packages have versions of their own, and any versions of them can be mixed.

## My picks

The libraries I reach for out of habit, as far as they seemed to suit Blood.

| Package | What it does | Where it comes from |
|---|---|---|
| [`ripple`](pkgs/ripple) | Recomputes only what a change can affect | My MoonBit library [mizchi/ripple](https://github.com/mizchi/ripple) |
| [`pixelmatch`](pkgs/pixelmatch) | Compares two images pixel by pixel | My MoonBit library [mizchi/pixelmatch](https://github.com/mizchi/pixelmatch-mbt) |
| [`png`](pkgs/png) | Reads and writes PNG images | My MoonBit library [mizchi/image](https://mooncakes.io/docs/mizchi/image@0.5.0) |
| [`parquet_columns`](pkgs/parquet_columns) | Reads and writes the integer columns of Parquet files | My MoonBit library [mizchi/parquet](https://github.com/mizchi/parquet-mbt) |
| [`wasm`](pkgs/wasm) | Turns WebAssembly modules and components into native executables, and runs them | Written here |
| [`wasm_bind`](pkgs/wasm_bind) | Writes the JavaScript and TypeScript to call Blood from JavaScript and back | Written here, after [wasm-bindgen](https://crates.io/crates/wasm-bindgen) |
| [`wit_bind`](pkgs/wit_bind) | Reads WIT and makes WebAssembly components from Blood, with async and streams | Written here, after [wit-bindgen](https://crates.io/crates/wit-bindgen) |
| [`sqlite`](pkgs/sqlite) | Reads and writes SQLite databases | A rewrite of [SQLite](https://www.sqlite.org/) 3.55.0 |
| [`rigid`](pkgs/rigid) | Rigid bodies in 2D and 3D, and breakable voxels | Written here |
| [`sand`](pkgs/sand) | Falling particles in the style of Noita | Written here |
| [`kv_store`](pkgs/kv_store) | A key-value store with a write-ahead log | Written here |
| [`flatbuffers`](pkgs/flatbuffers) | Reads and writes FlatBuffers, with the schema generated from Blood structs | Written here |
| [`snapshot`](pkgs/snapshot) | Saves the contents of `kv_store` as FlatBuffers, and looks keys up in them | Written here |
| [`plan`](pkgs/plan) | Finish times and the critical path of tasks that depend on each other | Written here |

### Ported from MoonBit

How to use them is in the READMEs of [`ripple`](pkgs/ripple), [`pixelmatch`](pkgs/pixelmatch), [`png`](pkgs/png) and [`parquet_columns`](pkgs/parquet_columns). [Another page](tests/ports/README.md) says how to compare them with the originals.

```sh
just ripple           # update the inputs 7 times; show query results and how often queries ran in total
just pixelmatch       # demo that compares two pixels
just png count a.png b.png       # number of pixels that differ between two PNG files
just png diff a.png b.png > diff.png
just png diff a.png b.png --fast > fast.png  # lossless compression that favours speed
just png-test          # interoperability tests with MoonBit and libpng
just png-bench         # measure PNG reading, writing and filters
just ports-bench      # measure SIMD and threads in pixelmatch, and ripple and parquet
just ports-bench --moonbit  # compare with the native MoonBit versions on the same input
just ports-bench --moonbit-byte  # compare the Int32 and Byte versions of pixelmatch with the Blood version
sample=$(mktemp)
just parquet encode examples/columns.json > "$sample"
just parquet "$sample" amount id  # read integer columns with NULLs, in the order given
just ports-test       # tests of the 3 libraries, and comparison with the MoonBit versions
```

[Measurement conditions and results](bench/PORTS.md) shows how speed changes with the share of differing pixels, with anti-aliasing detection and with the number of threads.

### Wasm runtime

Runs WebAssembly modules and components by turning them into native executables. The first run translates straight to machine code so the program starts at once; later runs use a version that goes through C and is optimised by Clang. It supports `async` in the Component Model, and WASI 0.3 (`cli`, `clocks`, `random` and `filesystem`).

```sh
just wasm-rt run --dir . app.wasm one two   # run
just wasm-rt compile app.wasm app           # make a standalone executable
just wasm-rt-test                           # the official specification tests and the WASI tests
just wasm-rt-bench                          # compare with the other runtimes on PATH
just wasm-rt-bench-async                    # compare async calls and streams with Wasmtime
```

[What it supports and how it works](pkgs/wasm/README.md), [what makes it fast](docs/blood-wasm-perf.md), and [measurement results](bench/WASM.md).

### Calling Blood from JavaScript

[`wasm_bind`](pkgs/wasm_bind) reads the public functions, types and services of Blood files. It writes the code on both sides of the calls, and the TypeScript types. Text, lists, structs, enums and failures arrive as ordinary JavaScript values, and types with private parts as classes.

```sh
just wasm-bind app.blood --build   # app.wasm, app.js and app.d.ts
just wasm-bind-test                # run the generated modules in Node.js
just wasm-bind-bench               # compare with wasm-bindgen
```

### WebAssembly components

[`wit_bind`](pkgs/wit_bind) reads interfaces in WIT, the language of the Component Model. It writes Blood types and services for them, and makes the component. The component can be used from other languages, and can implement WASI 0.2 and 0.3, such as an HTTP service.

```sh
just wit-bind wit --stubs              # the functions that the world asks for
just wit-bind wit --out . --build      # app.wasm
just wit-bind-test                     # make and run the examples of its README
just wit-bind-test-official SRC SRC    # the tests of wit-bindgen and wasm-tools, with Rust on the other side
just wit-bind-bench                    # compare with wit-bindgen
```

### Physics engines

[2D and 3D rigid bodies, breakable 3D voxels](pkgs/rigid), and [falling particles in the style of Noita](pkgs/sand), written with only the standard library of Blood.

![A building is hit by a wrecking ball and blown up at its base](docs/images/voxel.png)

```sh
just physics-demo voxel > voxel.png  # sand and rigid2 are there too
just physics-test                    # 4 kinds of tests
just physics-bench                   # measure; arguments add Box2D, Box3D, Rapier and others to the comparison
```

[Measurement conditions and results](bench/PHYSICS.md) compares the speed with existing engines, and says what reached 10 times their speed and what did not.

### SQLite rewritten in Blood

[What is covered, how it compares with the original, and how to fix incompatibilities](pkgs/sqlite/README.md). The goal is to read and write the same files as SQLite 3.55.0, and to return the same values, column names and errors for the same SQL.

```sh
just sqlite :memory: "SELECT sqlite_version(), json('{ \"a\": 1 }')"
just sqlite demo.db "CREATE TABLE t(id INTEGER PRIMARY KEY, name); INSERT INTO t(name) VALUES('りんご')"
just sqlite --header demo.db "SELECT * FROM t"
just sqlite demo.db < script.sql   # read SQL from standard input
just sqlite-test                   # differential tests against the original
just sqlite-audit                  # audit that includes features not supported yet
just sqlite-bench                  # compare speed with the original
```

### A KV store, and its snapshots

[A key-value store with a WAL](pkgs/kv_store) that recovers after a power loss, [its contents as FlatBuffers](pkgs/snapshot), and [a model of the WAL in the browser](web/model).

```sh
just kv put name mizchi
just kv get name       # mizchi
just kv-diff           # compare two sample WALs
just kv-crash          # power losses and failures at many points
just flat              # write a snapshot in memory and read it back
just model-web         # look at the states of the WAL at http://127.0.0.1:8765/
just wasm-demo         # run the store as WebAssembly
```

### Finish times of tasks

[`plan`](pkgs/plan) works out when each task can start, and the critical path.

```sh
just plan examples/build.json
```

## Ports of the top crates

These were not picked by taste. They come from the 3000 most downloaded crates of crates.io, leaving out what the standard library and the official packages of Blood already provide, and what is tied to Rust, an operating system or a remote service. The interfaces follow the conventions of Blood, not those of the original. The same input is given to the original crate and to the port, and the outputs are compared.

[CRATES.md](CRATES.md) lists all 178 crates by rank, with how they were selected, what was left out and how they are compared. By field, the packages are:

| Field | Packages |
|---|---|
| Text | [`diagnostic`](pkgs/diagnostic), [`handlebars`](pkgs/handlebars), [`heck`](pkgs/heck), [`inflector`](pkgs/inflector), [`interner`](pkgs/interner), [`natord`](pkgs/natord), [`pretty`](pkgs/pretty), [`roff`](pkgs/roff), [`rope`](pkgs/rope), [`shellexpand`](pkgs/shellexpand), [`shlex`](pkgs/shlex), [`slug`](pkgs/slug), [`strsim`](pkgs/strsim), [`terminfo`](pkgs/terminfo), [`textwrap`](pkgs/textwrap), [`tinytemplate`](pkgs/tinytemplate), [`tree`](pkgs/tree), [`truncate`](pkgs/truncate), [`unescaper`](pkgs/unescaper), [`wildmatch`](pkgs/wildmatch), [`winnow`](pkgs/winnow) |
| Unicode and languages | [`bidi`](pkgs/bidi), [`caseless`](pkgs/caseless), [`deunicode`](pkgs/deunicode), [`encoding`](pkgs/encoding), [`langid`](pkgs/langid), [`linebreak`](pkgs/linebreak), [`normalization`](pkgs/normalization), [`num_format`](pkgs/num_format), [`security`](pkgs/security), [`segmentation`](pkgs/segmentation), [`stemmer`](pkgs/stemmer), [`stringprep`](pkgs/stringprep), [`ucd`](pkgs/ucd) |
| Web, HTTP and mail | [`css`](pkgs/css), [`data_url`](pkgs/data_url), [`email`](pkgs/email), [`graphql`](pkgs/graphql), [`html_parser`](pkgs/html_parser), [`http_auth`](pkgs/http_auth), [`http_range`](pkgs/http_range), [`iri`](pkgs/iri), [`linkify`](pkgs/linkify), [`mail`](pkgs/mail), [`mail_word`](pkgs/mail_word), [`multipart`](pkgs/multipart), [`nested_query`](pkgs/nested_query), [`public_suffix`](pkgs/public_suffix), [`selectors`](pkgs/selectors), [`sourcemap`](pkgs/sourcemap), [`structured_fields`](pkgs/structured_fields) |
| JSON | [`json5`](pkgs/json5), [`json_canonical`](pkgs/json_canonical), [`json_comments`](pkgs/json_comments), [`json_patch`](pkgs/json_patch), [`json_schema`](pkgs/json_schema), [`jsonpath`](pkgs/jsonpath) |
| Other data formats | [`bincode`](pkgs/bincode), [`borsh`](pkgs/borsh), [`bson`](pkgs/bson), [`cfb`](pkgs/cfb), [`ini`](pkgs/ini), [`maxminddb`](pkgs/maxminddb), [`plist`](pkgs/plist), [`resolv_conf`](pkgs/resolv_conf), [`rlp`](pkgs/rlp), [`ron`](pkgs/ron), [`scale`](pkgs/scale) |
| Encodings of bytes | [`bech32`](pkgs/bech32), [`bip39`](pkgs/bip39), [`bs58`](pkgs/bs58), [`cesu8`](pkgs/cesu8), [`cobs`](pkgs/cobs), [`multibase`](pkgs/multibase), [`pretty_hex`](pkgs/pretty_hex), [`quoted_printable`](pkgs/quoted_printable), [`z85`](pkgs/z85) |
| Compression | [`bzip2`](pkgs/bzip2), [`lzw`](pkgs/lzw), [`zopfli`](pkgs/zopfli) |
| Cryptography | [`aes`](pkgs/aes), [`blowfish`](pkgs/blowfish), [`cipher`](pkgs/cipher), [`des`](pkgs/des), [`gcm_siv`](pkgs/gcm_siv), [`otp`](pkgs/otp), [`ripemd`](pkgs/ripemd), [`salsa20`](pkgs/salsa20), [`twofish`](pkgs/twofish) |
| Hashes and checksums | [`cityhash`](pkgs/cityhash), [`crc`](pkgs/crc), [`murmur3`](pkgs/murmur3), [`seahash`](pkgs/seahash) |
| Random numbers and identifiers | [`distr`](pkgs/distr), [`nanoid`](pkgs/nanoid), [`rng`](pkgs/rng), [`ulid`](pkgs/ulid) |
| Images, fonts, sound and video | [`atlas`](pkgs/atlas), [`color_quant`](pkgs/color_quant), [`fax`](pkgs/fax), [`lab`](pkgs/lab), [`ogg`](pkgs/ogg), [`tiff`](pkgs/tiff), [`ttf`](pkgs/ttf), [`y4m`](pkgs/y4m) |
| Numbers and statistics | [`approx`](pkgs/approx), [`bm25`](pkgs/bm25), [`cassowary`](pkgs/cassowary), [`complex`](pkgs/complex), [`ddsketch`](pkgs/ddsketch), [`half`](pkgs/half), [`hdr`](pkgs/hdr), [`js_number`](pkgs/js_number), [`ndarray`](pkgs/ndarray), [`primes`](pkgs/primes), [`robust`](pkgs/robust), [`smawk`](pkgs/smawk), [`stats`](pkgs/stats), [`unit_prefix`](pkgs/unit_prefix) |
| Data structures | [`aho_corasick`](pkgs/aho_corasick), [`arraydeque`](pkgs/arraydeque), [`bimap`](pkgs/bimap), [`bit_packing`](pkgs/bit_packing), [`bit_vec`](pkgs/bit_vec), [`double_array`](pkgs/double_array), [`ego_tree`](pkgs/ego_tree), [`fst`](pkgs/fst), [`fuse_filter`](pkgs/fuse_filter), [`grid`](pkgs/grid), [`hashbag`](pkgs/hashbag), [`interval_tree`](pkgs/interval_tree), [`itertools`](pkgs/itertools), [`linked_list`](pkgs/linked_list), [`litemap`](pkgs/litemap), [`min_max_heap`](pkgs/min_max_heap), [`ordered_multimap`](pkgs/ordered_multimap), [`permutation`](pkgs/permutation), [`persistent`](pkgs/persistent), [`priority_queue`](pkgs/priority_queue), [`rangemap`](pkgs/rangemap), [`ranked_set`](pkgs/ranked_set), [`rtree`](pkgs/rtree), [`segment_tree`](pkgs/segment_tree), [`smallvec`](pkgs/smallvec), [`succinct`](pkgs/succinct), [`suffix_array`](pkgs/suffix_array), [`union_find`](pkgs/union_find), [`zerotrie`](pkgs/zerotrie) |
| Dates, versions and other notations | [`cvss`](pkgs/cvss), [`demangle`](pkgs/demangle), [`humantime`](pkgs/humantime), [`iso8601`](pkgs/iso8601), [`spdx`](pkgs/spdx), [`version`](pkgs/version) |

Seven more packages hold parts that these ports share: [`cff`](pkgs/cff), [`http_text`](pkgs/http_text), [`ifd`](pkgs/ifd), [`json_place`](pkgs/json_place), [`json_value`](pkgs/json_value), [`outline`](pkgs/outline) and [`packed`](pkgs/packed). They come along with the packages that need them.

```blood
let page = html_parser.parse("<ul><li>1<li class=x>2</ul>")
let found = selectors.select(selectors.parse("li.x")?, page, page.root() ?? 0)
page.text(found[0]) // "2"
```

```sh
just crates-test                     # tests, the examples in the READMEs, and comparison with the original crates
python3 tests/crates/check.py html   # compare only the ones you pick
just crates-bench                    # compare the speed with the original crates
just crates-tables                   # regenerate the *_data.blood files, such as character tables
```

[The speed of every port](pkgs/README.md) is on one page. [Speed of the ports against the original crates](bench/CRATES.md) has the measurements, and says what made ports slow and what fixed them.

## Working on this repository

What is not meant for other projects is outside `pkgs/`: [the command-line programs](cli), [the benchmarks](bench), [the comparison with the original crates](tests/crates), and [a model of the WAL that runs in the browser](web/model).

### Adding a new package

To add a package, make a folder in `pkgs/` with a `package.blood`, a `README.md` and a `LICENSE`. Blood checks fetched packages more strictly than those in this workspace:

- The name must not be that of an official package. That is why there is `kv_store` and not `kv`.
- `caps` in `package.blood` lists the access that the package needs, such as files or threads. `blood pkg add` then tells the user what to allow.
- Programs that set up real services, like `provide { std.tasks.PoolTasks }`, go in `cli/`. Tests that do so go in a file named `*_tests.blood`.

Then list it in this README under [my picks](#my-picks), or, if it is a port of a top crate, in [CRATES.md](CRATES.md#ported-crates) and in [the table by field](#ports-of-the-top-crates). For a port, `just crates-bench --write` then measures it and fills in its README and [the page with all speeds](pkgs/README.md).

### Releasing

Only packages that have changed since their last release get a new tag. Changes to nothing but a README or tests do not count, because they make no difference to the projects that use the package.

```sh
just tags                     # show what has changed since the last release
just tags --bump patch        # raise the version of what has changed (0.1.0 → 0.1.1)
just tags --bump minor css    # raise only css and the packages released with it (0.1.0 → 0.2.0)
just tags --push              # when that is merged into main: tag the new versions there and push the tags
```

### Turning a month into a quarter

A first program to try Blood with. The code and the tests are in [main.blood](main.blood).

```sh
just run       # 4月 → Q2
just run 12    # 12月 → Q4
just test
just check
```

The output is in Japanese: `4月` is April and `12月` is December. To run it directly with the Blood CLI, use `blood run -- 12`.

#### Things to try

1. Run `just run 13`. At run time, `Month.check(13)` returns `.None` and an error message appears.
2. Change `quarter(3)` in the tests to `quarter(13)` and run `blood check`. For a constant, being out of range is found at compile time. Change it back to `3` afterwards.
3. In the `print the quarter` test, change `push_arg("12")` to `push_arg("7")` and run `just test`. Look at the difference between the expected value and the standard output, which `provide` replaced, and then make the expected value `7月 → Q3`.

`blood guide language` explains types and syntax, and `blood guide effects` explains `needs` and `provide`.

## Licence

[MIT](LICENSE). The ports in `pkgs/` have the copyright notices of the originals in their own `LICENSE`, and [some are under other licences](CRATES.md#licences).
