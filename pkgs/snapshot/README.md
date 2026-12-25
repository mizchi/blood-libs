# snapshot

Writes the contents of [`kv_store`](../kv_store) as a FlatBuffers file, and looks keys up without restoring the rest. It is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@snapshot-v0.1.0 --path pkgs/snapshot
```

```blood
let value = snapshot.Snapshot { entries: [
    snapshot.Entry { key: "language", value: "Blood" }
    snapshot.Entry { key: "name", value: "KV" }
] }
let bytes = snapshot.encode(value)?
let view = snapshot.open(bytes.view_of())?
view.lookup("name")? // => .Some(b"KV")
let sorted = view.sorted()?
sorted.lookup("language")? // => .Some(b"Blood")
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
just flat export blood_libs.wal > export.bkvs  # take the latest values out of an existing WAL
just flat get-sorted export.bkvs name 言語      # check the order once, then binary search in the order given
```

[The schema](../../examples/snapshot.fbs) has the identifier `BKVS`. `Snapshot` holds a 64-bit `revision` and a vector of `Entry`. The `key` and `value` of each `Entry` are required UTF-8 strings, and may be empty. `encode` and `export` write binary data to standard output. Send it to a file other than the input.

[Benchmark results and how to reproduce them](../../bench/README.md) covers writing, restoring everything, looking up the first and last entries, and output size.

### Reading values straight from the buffer

`SnapshotView`, for looking up keys, is written by hand and borrows only the range it needs.

```blood excerpt
let view = snapshot.open(bytes.view_of())?
let value = view.lookup("言語")?  // Option<[u8]>, borrowed from the original buffer
```

`get` reads the file into memory once, checks the keys from the start, and reads only the first value whose key matches. It checks the bounds and the UTF-8 of the fields it reaches. To check and restore every entry, use `decode`. In [the tests](flat_snapshot_tests.blood), the `open` and `lookup` that find a 64 KiB value have a `@budget` that allows 0 heap allocations and 0 buffer copies.

### Binary search over sorted keys

```blood excerpt
let sorted = snapshot.open(bytes.view_of())?.sorted()?
let name = sorted.lookup("name")?
let language = sorted.lookup("言語")?
```

[`sorted()`](flat_snapshot.blood) checks once, for every key, where it points, its length, its terminator and its UTF-8, and that the keys are in byte order. Where the order goes down, it returns `NotSorted { index }`. If the key is at the same position in every row, that relative position is kept in the view. If it varies by row, the vtable of each row is consulted.

`SortedSnapshotView` keeps borrowing the same immutable buffer, so a lookup does not check the form of the keys again and takes O(log n) comparisons. With duplicate keys it returns the first value. Only the value of the matching element is checked. [The benchmark](../../bench/README.md) measures the first check of all keys separately from reusing the view.

`get-sorted FILE KEY...` checks the order once per run and prints the values one per line, in the order of the keys given. The exit code is 1 if a key is not found, and 2 if the input is unsorted or invalid. For single reads, and for the output of `encode`, which keeps the order of its input, plain `get` works too.

`export` recovers a copy of a WAL that is no longer being written, in memory, and writes the keys that have not been deleted in byte order. It neither locks nor changes the original file. A WAL has no revision number, so `revision` is the default, 0.

`just flat-test` runs the Blood tests and [interoperability tests with the official compiler](../../tests/flat_interop.py). The latter need Python 3 and [flatc](https://flatbuffers.dev/flatc/), which `brew install flatbuffers` installs on macOS. It is looked for in `FLATC`, then `PATH`, then `.blood/tools/flatc`. Ordinary reading and writing needs only Blood.

## Speed

With the official C++ version of FlatBuffers as 1, on 1,000 to 10,000 entries of 64 bytes (Apple M5). Above 1, this package is faster.

| What is measured | Speed |
| --- | ---: |
| Write | 2.3–2.6 |
| Check, and restore everything | 1.1–1.2 |
| Check, and look 64 keys up by binary search | 1.3–1.6 |

[How it was measured](../../bench/README.md).

## Licence

MIT. See [LICENSE](LICENSE).
