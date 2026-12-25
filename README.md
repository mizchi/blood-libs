# Blood Libs

Experiments with command line tools and libraries written in [Blood](https://blood-lang.org/) 0.0.23. There is also a model checker for the WAL that runs in the browser.

[What it is like to use Blood](docs/using-blood.md) sums up what helped, what got in the way, how to design for the language and what makes it fast. [How to make Blood code fast](PERFORMANCE.md) covers what to measure, which work to move out of loops, and when to try `@inline(always)`.

## Packages

Every library is a package of its own in [`pkgs/`](pkgs). There are 152. Each has a README that says how to use it, where it comes from and how fast it is next to the original.

| Package | What it does |
|---|---|
| [`ripple`](pkgs/ripple) | Recomputes only what a change can affect (from MoonBit) |
| [`pixelmatch`](pkgs/pixelmatch) | Compares two images pixel by pixel (from MoonBit) |
| [`png`](pkgs/png) | Reads and writes PNG images (from MoonBit) |
| [`parquet_columns`](pkgs/parquet_columns) | Reads and writes the integer columns of Parquet files (from MoonBit) |
| [`wasm`](pkgs/wasm) | Turns WebAssembly modules and components into native executables, and runs them |
| [`wasm_bind`](pkgs/wasm_bind) | Writes the JavaScript and TypeScript to call Blood from JavaScript and back, as `wasm-bindgen` does for Rust |
| [`sqlite`](pkgs/sqlite) | SQLite rewritten in Blood |
| [`rigid`](pkgs/rigid) | Rigid bodies in 2D and 3D, and breakable voxels |
| [`sand`](pkgs/sand) | Falling particles in the style of Noita |
| [`kv_store`](pkgs/kv_store) | A key-value store with a write-ahead log |
| [`flatbuffers`](pkgs/flatbuffers) | Reads and writes FlatBuffers, with the schema generated from Blood structs |
| [`snapshot`](pkgs/snapshot) | Saves the contents of `kv_store` as FlatBuffers, and looks keys up in them |
| [`plan`](pkgs/plan) | Finish times and the critical path of tasks that depend on each other |
| [156 ports from crates.io](CRATES.md) | Cryptography, character encodings, HTML and CSS, data formats, images, fonts and more |

To add one to your project, name its tag and its folder. The packages it needs from this repository come along.

```sh
blood pkg add github:mizchi/blood_libs@heck-v0.1.0 --path pkgs/heck
```

**Packages that depend on each other, directly or through another package, are released together with one version.** Blood does not accept two packages that bring the same dependency from different commits, even if its contents are the same. So when you use `css` and `html`, for example, take the same version of both. All other packages have versions of their own, and any versions of them can be mixed.

Only packages that have changed since their last release get a new tag. Changes to nothing but a README or tests do not count, because they make no difference to the projects that use the package.

```sh
just tags                     # show what has changed since the last release
just tags --bump patch        # raise the version of what has changed (0.1.0 → 0.1.1)
just tags --bump minor css    # raise only css and the packages released with it (0.1.0 → 0.2.0)
just tags --push              # when that is merged into main: tag the new versions there and push the tags
```

What is not meant for other projects is outside `pkgs/`: [the command-line programs](cli), [the benchmarks](bench), [the comparison with the original crates](tests/crates), and [a model of the WAL that runs in the browser](web/model).

To add a package, make a folder in `pkgs/` with a `package.blood`, a `README.md` and a `LICENSE`. Blood checks fetched packages more strictly than those in this workspace:

- The name must not be that of an official package. That is why there is `kv_store` and not `kv`.
- `caps` in `package.blood` lists the access that the package needs, such as files or threads. `blood pkg add` then tells the user what to allow.
- Programs that set up real services, like `provide { std.tasks.PoolTasks }`, go in `cli/`. Tests that do so go in a file named `*_tests.blood`.

## Libraries ported from MoonBit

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

## Wasm runtime

Runs WebAssembly modules and components by turning them into native executables. The first run translates straight to machine code so the program starts at once; later runs use a version that goes through C and is optimised by Clang. It supports `async` in the Component Model, and WASI 0.3 (`cli`, `clocks`, `random` and `filesystem`).

```sh
just wasm-rt run --dir . app.wasm one two   # run
just wasm-rt compile app.wasm app           # make a standalone executable
just wasm-rt-test                           # the official specification tests and the WASI tests
just wasm-rt-bench                          # compare with the other runtimes on PATH
just wasm-rt-bench-async                    # compare async calls and streams with Wasmtime
```

[What it supports and how it works](pkgs/wasm/README.md), and [measurement results](bench/WASM.md).

## Calling Blood from JavaScript

[`wasm_bind`](pkgs/wasm_bind) reads the public functions, types and services of Blood files. It writes the code on both sides of the calls, and the TypeScript types. Text, lists, structs, enums and failures arrive as ordinary JavaScript values, and types with private parts as classes.

```sh
just wasm-bind app.blood --build   # app.wasm, app.js and app.d.ts
just wasm-bind-test                # run the generated modules in Node.js
just wasm-bind-bench               # compare with wasm-bindgen
```

## Physics engines

[2D and 3D rigid bodies, breakable 3D voxels](pkgs/rigid), and [falling particles in the style of Noita](pkgs/sand), written with only the standard library of Blood.

![A building is hit by a wrecking ball and blown up at its base](docs/images/voxel.png)

```sh
just physics-demo voxel > voxel.png  # sand and rigid2 are there too
just physics-test                    # 4 kinds of tests
just physics-bench                   # measure; arguments add Box2D, Box3D, Rapier and others to the comparison
```

[Measurement conditions and results](bench/PHYSICS.md) compares the speed with existing engines, and says what reached 10 times their speed and what did not.

## Libraries ported from the top crates of crates.io

156 crates that neither the standard library nor the official packages of Blood provide, picked from the top 3000 and ported. They cover cryptography, character encodings, HTML and CSS, data formats, images, fonts and more. [The list of ported crates](CRATES.md) leads to how to use each one and how it differs from the original.

```blood
let page = html.parse("<ul><li>1<li class=x>2</ul>")
let found = selectors.select(selectors.parse("li.x")?, page, page.root() ?? 0)
page.text(found[0]) // "2"
```

```sh
just crates-test                     # tests, the examples in the READMEs, and comparison with the original crates
python3 tests/crates/check.py html   # compare only the ones you pick
just crates-bench                    # compare the speed with the original crates
just crates-tables                   # regenerate the *_data.blood files, such as character tables
```

[Speed of the ports against the original crates](bench/CRATES.md) has the measurements, and says why the slowest ports are slow.

## SQLite rewritten in Blood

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

## A KV store, and its snapshots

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

## Finish times of tasks

[`plan`](pkgs/plan) works out when each task can start, and the critical path.

```sh
just plan examples/build.json
```

## Turning a month into a quarter

The code and the tests are in [main.blood](main.blood).

```sh
just run       # 4月 → Q2
just run 12    # 12月 → Q4
just test
just check
```

The output is in Japanese: `4月` is April and `12月` is December. To run it directly with the Blood CLI, use `blood run -- 12`.

### Things to try

1. Run `just run 13`. At run time, `Month.check(13)` returns `.None` and an error message appears.
2. Change `quarter(3)` in the tests to `quarter(13)` and run `blood check`. For a constant, being out of range is found at compile time. Change it back to `3` afterwards.
3. In the `print the quarter` test, change `push_arg("12")` to `push_arg("7")` and run `just test`. Look at the difference between the expected value and the standard output, which `provide` replaced, and then make the expected value `7月 → Q3`.

`blood guide language` explains types and syntax, and `blood guide effects` explains `needs` and `provide`.

## Licence

[MIT](LICENSE). The ports in `pkgs/` have the copyright notices of the originals in their own `LICENSE`, and [some are under other licences](CRATES.md#licences).
