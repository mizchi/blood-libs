# kv_store

A key-value store with a write-ahead log (WAL), for a single process. It is not called `kv` because Blood has an official package of that name, and a project cannot have both. It is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@kv_store-v0.1.0 --path pkgs/kv_store --caps Fs
```

`--caps Fs` lets it read and write files.

```blood
// A file system in memory. A real program says `needs { std.sys.Fs }` instead
provide { std.sys.MemFs } {
    let db = kv_store.Store.open("/app.wal")?
    defer db.close()
    db.write(.Put { key: "name", value: "Blood KV" })?
    db.get("name") // => .Some("Blood KV")
}
```

## A KV store with a WAL

Keys and values are UTF-8 strings. Each command below runs in its own process. On every start, `blood_libs.wal` is replayed from the beginning to restore the latest value of each key and the sizes of the records.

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

[WASI support in Blood 0.0.23](https://github.com/anomalyco/blood/blob/v0.0.23/docs/guide/ffi.md#webassembly) is limited to standard input and output. [The entry point of the Wasm version](../../cli/kv_wasm.blood) uses `MemFs` to run the same KV store as the native version. Input is read from standard input all at once, up to EOF.

- Given [an array of commands in JSON](../../examples/kv.json), it runs them in order on the same WAL in memory. Each command is an array of strings, the arguments of the CLI. It stops at the first error. Paths given to `--db` are in memory too and disappear at the end.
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

In [the failing examples](../../examples/linear.blood.fail), forgetting to close gives `linear_not_consumed` and closing twice gives `use_after_move`. What `fork` returns is linear too, so receiving it and leaving it alone is refused. `just kv-linear` succeeds when all 3 errors appear. It needs Python 3.

### Metaprogramming

[KeyGroups](../../cli/kv_diff.blood) is a trait defined here. With `@derive(KeyGroups)`, `derive_key_groups`, which is written in Blood, reads the fields of `Diff` at compile time and generates a call to `print_group` for each. If you reorder the fields of `Diff` and run `just kv-derive`, the order of the generated calls changes too.

### Structured Concurrency

```blood excerpt
let (left, right) = all { load(before)?, load(after)? }
compare(left, right)
```

[diff_wals](../../cli/kv_diff.blood) reads and recovers both files concurrently on `PoolTasks`. The results come back in the order written. If one fails, the other is asked to cancel, and the error is passed on after it has finished. No child task is left once `all` has been left.

## Speed

Not measured.

## Licence

MIT. See [LICENSE](LICENSE).
