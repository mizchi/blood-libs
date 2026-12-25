# How to make Blood code fast

Binary search for 64 keys among 10,000 entries took 46.79 µs including the check that they are sorted, and 2.76 µs when the same view was reused. Checking all the keys took 44.14 µs by itself. To make the first run faster, start with the loop that goes over every entry.

This note uses [measurements of FlatBuffers](bench/README.md) as the example and gives an order in which to work. They were taken on an Apple M5 with Blood 0.0.22, native code built with `--release --opt 3`. Unless noted, keys are 8 bytes of ASCII and values are 64 bytes. File I/O is not included.

## 1. Measure preparation and repetition separately

With the same input, measure "only the preparation", "from the preparation to returning a result" and "the work repeated after the preparation" separately. In [the measuring code](bench/flat.blood), the difference is on which side of the measured part the line that makes the view stands.

```blood
measure("sorted.check", count) { snapshot.open(data)?.sorted()?.len() }?
let sorted = snapshot.open(data)?.sorted()?
measure("sorted.batch64", expected) {
    lookup_many(snapshot.open(data)?.sorted()?, keys)?
}?
measure("sorted.warm64", expected) { lookup_many(sorted, keys)? }?
```

`sorted` is made before measuring. `measure` repeats the work with `std.perf.Bencher` and passes what it returns to `std.u64.black_box`. The lengths and last bytes of the results are added up and compared with the expected value. Even when something looks faster, check that the work was not optimised away and that it does not return a different result.

## 2. Borrow and read only what you need

| What you want to read | What was measured | Median for 10,000 entries |
|---|---|---:|
| The first key, once | `open` and a linear search | 0.015 µs |
| 64 keys spread over the whole | 64 linear searches | 1,292.43 µs |
| The same 64 keys, from sorted data | 1 check of the order and 64 binary searches | 46.79 µs |
| Every entry, owned | Restoring everything with `decode` | 307.46 µs |

[The lookup API](pkgs/snapshot/flat_snapshot.blood) returns `Option<[u8]>` and names what it borrows from with `from { v }`. If you finish comparing or printing while the original buffer is alive, no `str` has to be made for each value.

Even code that borrows can allocate or copy somewhere inside a function. So the helper function in [the test that finds a 64 KiB value](pkgs/snapshot/flat_snapshot_tests.blood) has the limits below. They cover opening the buffer up to comparing the value. Making the test data is left outside.

```blood
@budget(max_heap_allocs: 0, max_buffer_copies: 0)
```

## 3. Let a type carry a condition that was checked once

[`SnapshotView.sorted()`](pkgs/snapshot/flat_snapshot.blood) checks where every key points, its length, its terminator, its UTF-8 and the order, and returns a `SortedSnapshotView`. Only this type can skip checking the keys again, on the same immutable buffer. If the key is at the same position in every row, that relative position is kept too. If the positions differ, the vtable of each row is read.

The values have not been checked yet. A value is checked only when its row matches. Keep tests for input in reverse order, for corrupt keys and values, and for returning the first value when keys are duplicated.

The effect of this change was measured before trying inlining. Looking up 64 keys again went from 8.52 to 3.92 µs. On the other hand, finding the shared position made the first check go from 62.97 to 64.24 µs. For a single lookup near the start, a linear search, which needs no check of the order, is faster.

## 4. When processing everything, do less inside the loop

- **If you know how many items will come out, reserve the capacity first.** [`read_tables`](pkgs/flatbuffers/flatbuffers.blood) checks that the input vector fits in the buffer and makes the destination with `std.Vec.with_capacity<T>(items.len())`. The allocations for the strings that each element owns remain.
- **Do the conversion to a string and the check together.** [`read_string`](pkgs/flatbuffers/flatbuffers.blood) checks the bounds and the terminator, then restores the text with `std.bytes.to_str_ascii` if it is ASCII and with `std.text.from_utf8_slice` otherwise. This removed a full pass over the UTF-8 before the conversion. Input with a lot of Japanese may be read a little more, for the ASCII check, so measure with real data too.
- **Compute at compile time what the types decide.** [The `@derive` implementation](pkgs/flatbuffers/flat_derive.blood) turned the field positions and the vtable of `Entry` into constants. Writing 1,000 entries went from 14.76 to 11.61 µs, and the output was the same byte for byte. `just flat-derive` shows the `push_u64_le` calls and fixed offsets in `write_table` of `Entry`.

In a separate measurement that changed only the reservation, restoring all 10,000 entries took 354.10 µs starting from an empty `Vec`, and 350.40 µs with the capacity given. Of 60 pairs run in alternating order, 42 got faster. The medians differ by about 1%, so reserving alone did not save much on this input.

## 5. Try inlining where calls remain

The check of the order calls `table_at` from `Tables.get`, and `string_bounds` and `required` from `Table.string_range`, for every row. When these are expanded into the caller, the compiler can optimise the passing of tables and the computation of field positions together.

To isolate the effect, only the 6 uses of `@inline(always)` in the current [flatbuffers.blood](pkgs/flatbuffers/flatbuffers.blood) were added or removed. Both versions were put in one executable, and these are medians of 60 pairs run in alternating order. The time is the total for checking the order of 10,000 entries and looking up 64 keys, measured separately from the ordinary benchmark at the top. The 256-byte keys are the 8-byte serial numbers followed by 248 bytes of the same character.

| Key length | Left to the compiler | Forced inlining | Pairs that got faster |
|---:|---:|---:|---:|
| 8 B | 62.97 µs | 44.06 µs | 60 / 60 |
| 256 B | 87.93 µs | 65.73 µs | 59 / 60 |

Building [the benchmark itself](bench/flat.blood) with each of the two versions, the machine code (`__text`), measured with `size -m` on macOS, grew from 256,892 to 259,580 bytes. Limit this to code that runs often, and look at both speed and code size.

## Checking a change

Run these at the root of the repository. See also [the tools you need and the conditions of the comparison](bench/README.md).

```sh
just check       # type checking and lint
just test        # tests of the whole package
just flat-test   # native tests, and interoperability with flatc
just flat-bench  # medians, quartiles and numbers of heap allocations
```

Keep the input and the build settings the same before and after a change. `just flat-bench` measures the current version and updates `dist/flat-bench.json` every time, so save the earlier results under another name. The table is in µs, and `ns_per_op` in the JSON is in ns. To improve the first run, compare the median and the middle 50% of `sorted.batch64`. To improve repeated runs, compare those of `sorted.warm64`.
