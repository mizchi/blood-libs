# Blood Playground

Experiments with command line tools and libraries written in [Blood](https://blood-lang.org/) 0.0.22. There is also a model checker for the WAL that runs in the browser.

[What it is like to use Blood](docs/using-blood.md) sums up what helped, what got in the way, how to design for the language and what makes it fast. [How to make Blood code fast](PERFORMANCE.md) covers what to measure, which work to move out of loops, and when to try `@inline(always)`.

## Libraries ported from MoonBit

[How to use `ripple`, `pixelmatch`, the PNG part of `image`, and `parquet`, and what they cover](PORTS.md) describes the Blood APIs and how to compare them with the original implementations.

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

[What it supports and how it works](WASM.md), and [measurement results](bench/WASM.md).

## Physics engines

[2D and 3D rigid bodies, falling particles in the style of Noita, and breakable 3D voxels](PHYSICS.md), written with only the standard library of Blood.

![A building is hit by a wrecking ball and blown up at its base](physics/images/voxel.png)

```sh
just physics-demo voxel > voxel.png  # sand and rigid2 are there too
just physics-test                    # 4 kinds of tests
just physics-bench                   # measure; arguments add Box2D, Box3D, Rapier and others to the comparison
```

[Measurement conditions and results](bench/PHYSICS.md) compares the speed with existing engines, and says what reached 10 times their speed and what did not.

## Libraries ported from the top crates of crates.io

156 crates that neither the standard library nor the official packages of Blood provide, picked from the top 3000 and ported. They cover cryptography, character encodings, HTML and CSS, data formats, images, fonts and more. [The list of ported crates](CRATES.md) leads to how to use each one and how it differs from the original.

```blood
let page = playground.html.parse("<ul><li>1<li class=x>2</ul>")
let found = playground.selectors.select(playground.selectors.parse("li.x")?, page, page.root() ?? 0)
page.text(found[0]) // "2"
```

```sh
just crates-test                     # tests, the examples in the notes, and comparison with the original crates
python3 tests/crates/check.py html   # compare only the ones you pick
just crates-tables                   # regenerate the *_data.blood files, such as character tables
```

## SQLite rewritten in Blood

[What is covered, how it compares with the original, and how to fix incompatibilities](SQLITE.md). The goal is to read and write the same files as SQLite 3.55.0, and to return the same values, column names and errors for the same SQL.

```sh
just sqlite :memory: "SELECT sqlite_version(), json('{ \"a\": 1 }')"
just sqlite demo.db "CREATE TABLE t(id INTEGER PRIMARY KEY, name); INSERT INTO t(name) VALUES('りんご')"
just sqlite --header demo.db "SELECT * FROM t"
just sqlite demo.db < script.sql   # read SQL from standard input
just sqlite-test                   # differential tests against the original
just sqlite-audit                  # audit that includes features not supported yet
just sqlite-bench                  # compare speed with the original
```

## Reading and writing KV snapshots with FlatBuffers

```sh
just flat                                      # write in memory and read back
just flat-derive                               # show the generated code of Entry and Snapshot
just flat schema                               # print the generated .fbs to standard output
just flat-schema                               # update examples/snapshot.fbs
just flat-test                                 # check that the generated files match, and interoperability with flatc
just flat-bench                                # measure JSON and FlatBuffers in Blood, and the official C++ version
just flat encode examples/snapshot.json > demo.bkvs
just flat get demo.bkvs 言語                    # 日本語 🩸
just flat decode demo.bkvs                     # show all entries as JSON
just flat export playground.wal > export.bkvs  # take the latest values out of an existing WAL
just flat get-sorted export.bkvs name 言語      # check the order once, then binary search in the order given
```

[The schema](examples/snapshot.fbs) has the identifier `BKVS`. `Snapshot` holds a 64-bit `revision` and a vector of `Entry`. The `key` and `value` of each `Entry` are required UTF-8 strings, and may be empty. `encode` and `export` write binary data to standard output. Send it to a file other than the input.

[Benchmark results and how to reproduce them](bench/README.md) covers writing, restoring everything, looking up the first and last entries, and output size.

### Generating the .fbs, reading and writing from structs

[`Entry` and `Snapshot`](flat_snapshot.blood) are where the schema is defined. With `@derive`, [a deriver written in Blood](flat_derive.blood) reads the types and defaults at compile time, and generates [the text of the .fbs](flat_schema.blood) from the same information as `read_table` and `write_table`.

```blood
@derive(playground.flatbuffers.FlatBuffers, std.Json, Eq)
@std.Json(deny_unknown_fields)
@playground.flatbuffers.FlatBuffers(fbs_namespace: "Playground.KV", identifier: "BKVS", extension: "bkvs")
pub struct Snapshot {
    pub revision: u64 = 0
    pub entries: Vec<Entry>
}
```

Given a root type, the tables it refers to are also written, once each. The namespace, the 4-byte identifier and the extension come from the attributes of the root type. Reading and writing `Snapshot` as binary data takes the identifier from the same attributes.

```blood
let fbs = playground.flatbuffers.FlatBuffers.schema<Snapshot>()
let id = playground.flatbuffers.FlatBuffers.file_identifier<Snapshot>()
let bytes = playground.flatbuffers.encode(value, id)?
let restored = playground.flatbuffers.decode<Snapshot>(bytes.view_of(), id)?
```

| Field in Blood | In the .fbs | Rules for reading and writing |
|---|---|---|
| `u64` | `ulong` | Uses a default given as an integer literal, or 0 if there is none. A value equal to the default is not written |
| `str` | `string (required)` | Required. Empty strings are stored too |
| `Vec<T>` | `[T] (required)` | Required. The element type needs `FlatBuffers` too |

After changing a type, regenerate [the schema to distribute](examples/snapshot.fbs) with `just flat-schema`. Generating it needs only Blood. `just flat-test` fails if the saved file differs from the generated text, and passes the generated text to `flatc` if they match.

Fields are numbered from 0 in the order they are declared. Following [the rules for changing a schema](https://flatbuffers.dev/evolution/), [the tests](flat_snapshot_tests.blood) include an example that adds `epoch: u64 = 7` at the end without moving the existing fields. Reading old data with the new type gives an `epoch` of 7. Reading new data with the old type skips the added field.

### Layout specialised at compile time

[`emit_header`](flat_derive.blood) computes the length of the vtable, the length of the fixed part of the body and the position of each reference from the field types, and packs them into little-endian 64-bit constants and a final 32-bit constant. For `Entry`, the 16-bit values `[8, 12, 4, 8]` become one constant, which is written only for the first element of the vector. `just flat-derive` shows the expanded code.

When [writing `Snapshot`](flat_writer.blood), the position of `revision`, which can be left out when it has its default value, starts as 0. The body size and the field position are filled in only when there is a value. Relative offsets, such as those of strings, are filled in once the positions of the children are known. [Reading](flatbuffers.blood) follows [the binary format of FlatBuffers](https://flatbuffers.dev/internals/) and finds positions from the vtable of the input.

### Reading values straight from the buffer

`SnapshotView`, for looking up keys, is written by hand and borrows only the range it needs.

```blood
let view = playground.snapshot.open(bytes.view_of())?
let value = view.lookup("言語")?  // Option<[u8]>, borrowed from the original buffer
```

`get` reads the file into memory once, checks the keys from the start, and reads only the first value whose key matches. It checks the bounds and the UTF-8 of the fields it reaches. To check and restore every entry, use `decode`. In [the tests](flat_snapshot_tests.blood), the `open` and `lookup` that find a 64 KiB value have a `@budget` that allows 0 heap allocations and 0 buffer copies.

### Binary search over sorted keys

```blood
let sorted = playground.snapshot.open(bytes.view_of())?.sorted()?
let name = sorted.lookup("name")?
let language = sorted.lookup("言語")?
```

[`sorted()`](flat_snapshot.blood) checks once, for every key, where it points, its length, its terminator and its UTF-8, and that the keys are in byte order. Where the order goes down, it returns `NotSorted { index }`. If the key is at the same position in every row, that relative position is kept in the view. If it varies by row, the vtable of each row is consulted.

`SortedSnapshotView` keeps borrowing the same immutable buffer, so a lookup does not check the form of the keys again and takes O(log n) comparisons. With duplicate keys it returns the first value. Only the value of the matching element is checked. [The benchmark](bench/README.md) measures the first check of all keys separately from reusing the view.

`get-sorted FILE KEY...` checks the order once per run and prints the values one per line, in the order of the keys given. The exit code is 1 if a key is not found, and 2 if the input is unsorted or invalid. For single reads, and for the output of `encode`, which keeps the order of its input, plain `get` works too.

`export` recovers a copy of a WAL that is no longer being written, in memory, and writes the keys that have not been deleted in byte order. It neither locks nor changes the original file. A WAL has no revision number, so `revision` is the default, 0.

`just flat-test` runs the Blood tests and [interoperability tests with the official compiler](tests/flat_interop.py). The latter need Python 3 and [flatc](https://flatbuffers.dev/flatc/), which `brew install flatbuffers` installs on macOS. It is looked for in `FLATC`, then `PATH`, then `.blood/tools/flatc`. Ordinary reading and writing needs only Blood.

## Three language features, tried on the difference between WALs

```sh
just kv-diff                         # compare samples in memory
just kv-diff before.wal after.wal    # compare saved WALs
just kv-derive                       # show the render that the compiler generated
just kv-linear                       # check for 3 compile errors in a temporary package
```

The sample overwrites `message`, deletes `tmp`, adds `language` and then compacts. Only keys that changed are printed, and the keys on each line are sorted.

```text
added (1) ["language"]
changed (1) ["message"]
removed (1) ["tmp"]
```

Compare two files that are no longer being written: the original files are not locked while reading. Each is read into memory and recovered in a `MemFs` of its own task, so the original files do not change even if a half-written tail is found. If either cannot be read or is found to be corrupt, no difference is printed, and the file name and the error go to standard error.

### Linear Types

[Store](kv.blood) is a `linear struct`: its owner consumes the value exactly once before the end. [snapshot_from_wal](kv.blood) registers `defer db.close()` right after `Store.open`. `close(move db)` takes ownership, so trying to close it again is a compile error.

In [the failing examples](examples/linear.blood.fail), forgetting to close gives `linear_not_consumed` and closing twice gives `use_after_move`. What `fork` returns is linear too, so receiving it and leaving it alone is refused. `just kv-linear` succeeds when all 3 errors appear. It needs Python 3.

### Metaprogramming

[KeyGroups](kv_diff.blood) is a trait defined here. With `@derive(KeyGroups)`, `derive_key_groups`, which is written in Blood, reads the fields of `Diff` at compile time and generates a call to `print_group` for each. If you reorder the fields of `Diff` and run `just kv-derive`, the order of the generated calls changes too.

### Structured Concurrency

```blood
let (left, right) = all { load(before)?, load(after)? }
compare(left, right)
```

[diff_wals](kv_diff.blood) reads and recovers both files concurrently on `PoolTasks`. The results come back in the order written. If one fails, the other is asked to cancel, and the error is passed on after it has finished. No child task is left once `all` has been left.

## Comparing WAL recovery in the browser

```sh
just model-web          # build and serve at http://127.0.0.1:8765/
just model-web 9000     # use another port
```

The page is in Japanese. It first shows the counterexample of a model that leaves out a sync. 「再生」 (Play) walks through 5 steps from the initial state. Switching to 「同期あり」 (With sync) compares it with the same steps when the parent directory is synced. You can switch in the middle of the steps too.

| Sync of the parent directory | Result | States and transitions recorded | Last value that succeeded | After power loss |
|---|---|---|---|---|
| No (changed on purpose) | Violated, stopped at the shortest counterexample | 24 states, 84 transitions | new | old |
| Yes (the current procedure) | Proved, the finite model was fully explored | 12 states, 42 transitions | new | new |

Under 「全状態」 (All states), choosing a node shows its values and the transitions from that state. Numbers are in the order each search found the states, and a state that is visited again keeps its number. The arrow keys move back and forth.

[The entry point of the browser version](kv_checker.blood) explores the same [state machine with 1 key](kv_protocol.blood) as the tests, using `verify` of Blood, and returns the verdict, states, transitions and path as JSON. [The page](web/app.js) draws the result. The actual store is checked with `just kv-model`.

Building the browser version needs Clang with WebAssembly support and `wasm-ld`, and serving it locally needs Python 3. `just model-wasm` only generates `web/checker.wasm` for `wasm32-unknown-unknown`. The page runs from the static files in `web/`.

The browser tests use Node.js 24 or later, pnpm, Playwright and `wasm-tools`. The test environment is kept apart in `.e2e/`, so that the symbolic links of pnpm do not get in the way when Blood looks for sources.

```sh
pnpm --dir .e2e install --frozen-lockfile
pnpm --dir .e2e exec playwright install chromium
just model-test
```

## A KV store with a WAL

Keys and values are UTF-8 strings. Each command below runs in its own process. On every start, `playground.wal` is replayed from the beginning to restore the latest value of each key and the sizes of the records.

```sh
just kv put name mizchi
just kv get name                 # mizchi
just kv put name 'Blood KV'      # update the same key
just kv list                     # {"name":"Blood KV"}
just kv delete name
just kv list                     # {}
just kv --db demo.wal put x 42   # choose where to store
just kv --db demo.wal get x      # 42
```

The exit code of `get` is 1 if there is no such key. An empty string can be stored as a value. `delete` also works on keys that do not exist. For wrong arguments, a lock held by another process, I/O errors and a corrupt log, the CLI returns 2.

### Running as WebAssembly

```sh
just wasm-demo    # build dist/kv.wasm and run examples/kv.json in Wasmtime
just wasm-test    # validate the Wasm, compare its output with the native version, and read a WAL
just wasm         # only build
```

The target is `wasm32-wasip1` (WASI Preview 1). Building needs Clang with WebAssembly support and `wasm-ld`, running needs Wasmtime, and validating needs `wasm-tools`. On macOS, LLVM and LLD from Homebrew are looked for, and if there is no `wasm-ld`, the one that comes with stable in rustup is tried too. You can also set them with `BLOOD_CC` and `BLOOD_WASM_LD`.

[WASI support in Blood 0.0.22](https://github.com/anomalyco/blood/blob/v0.0.22/docs/guide/ffi.md#webassembly) is limited to standard input and output. [The entry point of the Wasm version](kv_wasm.blood) uses `MemFs` to run the same KV store as the native version. Input is read from standard input all at once, up to EOF.

- Given [an array of commands in JSON](examples/kv.json), it runs them in order on the same WAL in memory. Each command is an array of strings, the arguments of the CLI. It stops at the first error. Paths given to `--db` are in memory too and disappear at the end.
- Given a WAL made by the native version, it restores a copy and prints the latest keys and values as JSON. The original file is not changed.

```sh
echo '[["put","x","42"],["get","x"]]' | wasmtime dist/kv.wasm
just kv --db demo.wal put x 42
wasmtime dist/kv.wasm < demo.wal    # {"x":"42"}
```

### Compaction

After a `put` or `delete` is committed, the WAL is rewritten automatically if both of these hold, leaving only the latest `Put` of each current key.

- Overwritten or deleted `Put` records and `Delete` records add up to **64 KiB or more**
- They make up **50% or more** of the bytes of all records (not counting the first 8 bytes of the file)

This is checked on every write, and a write that meets the conditions waits until compaction is done. `get` and `list` never start it. `--compact-bytes N` changes the minimum number of bytes for that command, and 0 turns automatic compaction off. `compact` can be run by hand whether or not the conditions hold.

```sh
just kv --db auto.wal put x old
just kv --db auto.wal --compact-bytes 1 put x new  # overwriting with a value of the same length makes exactly half unneeded
just kv --db auto.wal get x                        # new
just kv --db demo.wal --compact-bytes 0 put x 43
just kv --db demo.wal compact    # show the number of keys and the bytes before and after
just kv --db demo.wal get x      # 43
```

If only the automatic compaction fails, the update is already committed, so the CLI prints `OK` to standard output and a warning to standard error, and exits with 0. The next write that meets the conditions tries again. From Blood code, give the minimum number of bytes as in `Store.open(path, 1024)`, and use `db.last_auto_compaction()` to see how the compaction that came with the last write went.

[Store.compact](kv_compact.blood) makes a new WAL in the same directory, syncs it, and replaces the old one in one step with `rename`. Both files are locked exclusively meanwhile, and after the replacement the lock carries over to the new file. You can go on appending with the same `Store`.

There has to be enough free space for the new WAL. If writing it fails before the replacement, the original WAL remains. If syncing the parent directory fails after the replacement, appending and compacting again are refused until the store is reopened. A WAL with several hard links is not supported, because the contents would then differ from link to link.

### Writing to disk before updating memory

1. [Store.open](kv.blood) locks the WAL exclusively and passes the committed records to `apply` in order. Even commands that only read may create the file or repair its tail.
2. `Store.write` leaves 1 byte free at the end of the log, writes the body, and syncs with `Fs.sync(fd, .Stable)`. The byte left free reads as zero.
3. It writes the commit mark `!` into that byte, syncs again, and then updates memory with `apply`. The CLI prints `OK` once all of this has succeeded.

[Reading and writing the WAL](kv_wal.blood) puts `BKV-WAL1` at the start of the file. Each record is a commit mark, a 16-byte header, and the update as JSON generated by `@derive(std.Json)`. The integers in the header are little-endian u32.

```text
! | BKV1 | length of JSON | CRC32 of JSON | CRC32 of the first 12 bytes of the header | JSON
```

An uncommitted tail, or a last record that was cut off, is truncated to the boundary before it. If the CRC of a complete, committed record does not match, it stops without changing the file. If an error occurs while syncing the commit mark, whether the old or the new value survived is not known until the store is reopened. After a failed write, appending to the same `Store` is not allowed.

### Trying out recovery

```sh
just kv-crash                       # run 6 kinds of failure with 256 seeds each, and check interruptions during replacement
blood test kv_tests.blood           # cut tails, corruption, exclusive locking and so on
blood test kv_compact_tests.blood   # appending after compaction, running out of space and so on
blood test kv_auto_tests.blood      # the thresholds of automatic compaction, retrying after a failure and so on
```

[The tests](kv_tests.blood) replace the file system with `MemFs` or `SimFs` through `provide`. With `SimDisk` they choose when a write or a sync fails, and check the values after a power loss. They do not touch the WALs you have.

[The compaction tests](kv_compact_tests.blood) use `sim_fs_cut_sweep` to reproduce a power loss before and after each file operation. They check that keys and values are unchanged after recovery, and that the WAL can be read without repairing its tail.

This is a store for learning, meant for a single process. The JSON of one update can be up to 16 MiB. The whole WAL is read on start. Values are stored in plain text. Compaction does not guarantee that old data is erased securely.

### Finding a missing sync by model checking

```sh
just kv-model
```

This uses [verify](https://github.com/anomalyco/blood/tree/v0.0.22/pkg/verify) of Blood. `just test` runs these 4 checks too.

1. [Syncing the parent directory](kv_protocol_tests.blood) is modelled as a state machine with 1 key. A successful write counts as one step, and 12 states and 42 transitions are explored, including power loss before and after the replacement, a failed sync, and reopening. It checks that the recovered value is that of the last update that succeeded. Deletions count as updates too.
2. Only the model is changed to leave out the sync, and it checks that the shortest counterexample below appears. Then the same operations are run on the current `Store`, with a power loss from `SimDisk`, to confirm that `new` survives.
3. [The reference model with 2 keys](kv_model_tests.blood) starts with both `x` and `y` set to `old`. Each key is `old`, `new` or deleted. Whether a manual compaction has just happened is distinguished as well, which makes 3 × 3 × 2 = 18 states. From each state, 6 updates and a manual compaction are tried.
4. In [the result returned to the browser](kv_checker.blood), it confirms that the operations are the same with and without the sync, and that only the value after the power loss changes, as expected.

```text
x = old
→ sync the temporary WAL → rename → compact reports success without syncing the parent directory
→ commit x = new with the same Store → power loss brings back the old WAL
→ x = old (the committed update is gone)
```

`try_conform` takes the shortest path to each state, adds one more step, and replays it on the implementation. Reopening on the way would make `Store.open` sync the parent directory, so each sequence of operations uses a new `SimDisk` and a single `Store`. The values of the 2 keys are compared both before the power loss and after reopening. The 126 transitions are checked with automatic compaction thresholds of 0 (off) and 1 byte, and with power loss seeds 0 and 1.

What is explored in full is this finite model. It does not cover every history of operations of the implementation, or corruption in the middle of a write. Tests that vary the point of interruption are run by `just kv-crash`.

## Working out finish times from task dependencies

```sh
just plan                      # the build example included here
just plan examples/build.json  # run with a file of your choice
just test                      # tests of all the command line tools
just check                     # type checking and lint
```

In [examples/build.json](examples/build.json), write the task name as `name`, the seconds it takes as `seconds` (a positive integer), and an array of the names of the tasks that have to finish first as `deps`. Without `deps`, a task can start at time 0. The order of the lines does not matter.

```text
直列 23秒 → 並列 13秒（10秒短縮）
1マス = 1秒

 0– 5秒 │█████        │ assets
 0– 2秒 │██           │ schema
 2– 8秒 │  ██████     │ compile
 2– 5秒 │  ███        │ lint
 8–10秒 │        ██   │ bundle
 8–12秒 │        ████ │ test
12–13秒 │            █│ package

クリティカルパス  schema → compile → test → package
```

The output is in Japanese. The first line says 23 seconds in series, 13 seconds in parallel, 10 seconds saved. The second says that one cell is 1 second, and the last line is the critical path.

It assumes that any number of tasks can run in parallel and that starting a task takes no time. The tasks themselves are not run. If several paths take the longest, one of them is shown.

### Try it

1. Change the `seconds` of `assets` from 5 to 12 and run `just plan`. The start of `bundle` moves from 8 to 12 seconds, and the whole takes 15 seconds. The new critical path is `assets → bundle → package`.
2. Add `"deps": ["package"]` to `schema`. The tasks that cannot start because they are caught in the cycle are shown.
3. Run the property test at the end of [plan_tests.blood](plan_tests.blood) with `blood test -k 'parallel branches' --seeds 256`. It varies how long two branches take, and checks that the parallel part takes as long as the longer one.

### Order to read the code in

- `Task` and `Plan` in [plan.blood](plan.blood) are the types of the input and output. `graph` turns names into indexes and registers, for each task, the tasks that wait for it.
- `schedule` in the same file fixes start times in the order in which the number of tasks being waited for reaches 0. Following `previous` backwards gives the critical path.
- `main` in [plan_cli.blood](plan_cli.blood) reads the file and turns the JSON into a `Vec<Task>` with the code generated by `@derive(std.Json)`. `render` turns the result into bars.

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
