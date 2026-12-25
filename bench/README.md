# KV snapshot benchmark

[How to make Blood code fast](../PERFORMANCE.md) covers how to divide what is measured, when to borrow and when to check, and what inlining does to speed and code size.

Run `just flat-bench` at the root of the repository. It needs Blood, Python 3, Clang or GCC, and `flatc` and the C++ headers of FlatBuffers in the same version. On macOS, `brew install flatbuffers` installs both the compiler and the headers. If they are somewhere else, set `CXX`, `FLATC` and `FLATBUFFERS_INCLUDE`. The last one is the directory that contains `flatbuffers/flatbuffers.h`.

The measurements are in microseconds per operation. The command shows the median, the first and third quartiles, and the number of heap allocations in Blood. Every sample is saved in nanoseconds, in `ns_per_op` of `dist/flat-bench.json`.

## Example measurements

Apple M5, macOS 26.6.2, Blood 0.0.22, Apple Clang 21.0.0, flatc 26.12.11. The table shows medians of 60 batches. Keys are 8 bytes, and "Value" is the number of bytes per entry.

| Entries | Value | Format | Output bytes | Write µs | Restore all µs | Find first µs | Find last µs |
|---:|---:|---|---:|---:|---:|---:|---:|
| 1,000 | 64 | Blood FlatBuffers | 104,044 | 11.45 | 28.58 | 0.015 | 4.03 |
| 1,000 | 64 | Blood JSON | 94,035 | 19.19 | 33.08 | 32.81 | 34.23 |
| 1,000 | 64 | C++ FlatBuffers | 104,048 | 26.03 | 33.07 | 3.45 | 5.11 |
| 10,000 | 64 | Blood FlatBuffers | 1,040,044 | 98.66 | 307.46 | 0.015 | 40.17 |
| 10,000 | 64 | Blood JSON | 940,035 | 188.02 | 341.70 | 342.72 | 355.59 |
| 10,000 | 64 | C++ FlatBuffers | 1,040,048 | 256.17 | 333.36 | 34.57 | 50.66 |
| 1,000 | 1,024 | Blood FlatBuffers | 1,064,044 | 48.06 | 51.79 | 0.023 | 4.11 |
| 1,000 | 1,024 | Blood JSON | 1,054,035 | 75.05 | 83.63 | 80.63 | 82.12 |
| 1,000 | 1,024 | C++ FlatBuffers | 1,064,048 | 72.32 | 53.54 | 3.51 | 5.38 |

All lookups in the table search in order from the start. For finding the last of 10,000 entries, it took 14.87 µs when the JSON had been restored once and kept, and 16.29 µs when a buffer verified once was reused in C++. These two leave the first pass out of the measurement.

With this input no string needs escaping, and JSON without blanks was the smallest. Blood FlatBuffers was about 10.6% larger with 64-byte values, and the difference shrank to about 0.95% with 1,024-byte values.

## Binary search over sorted keys

The unit is µs. The keys are distinct 8-byte ASCII strings. The array was divided into 64 equal parts, and the middle of each was looked up once, in shuffled order. Every lookup finds its key. `check` is the time to open the buffer and check the order. `batch64` is the total for 64 keys including one check. `warm64` is the total when reusing a view that has been checked. Each was measured independently.

| Entries | Value B | Check, Blood | Check, C++ | With check, Blood | With check, C++ | Reused, Blood | Reused, C++ |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 64 | 4.39 | 5.25 | 6.00 | 9.74 | 1.63 | 4.44 |
| 10,000 | 64 | 44.14 | 52.64 | 46.79 | 60.82 | 2.76 | 6.80 |
| 1,000 | 1,024 | 4.53 | 5.43 | 6.86 | 10.19 | 2.14 | 4.54 |

With 10,000 entries, including the check, Blood took 46.79 µs and C++ took 60.82 µs. The middle 50% were 46.35–47.48 µs and 59.79–61.52 µs. A linear search in Blood took 1,292.43 µs for the same 64 keys. All the lookups in Blood made 0 heap allocations.

- `sorted.*` in Blood checks where every key points, its terminator, its UTF-8 and the order, and checks values only in rows that match. Reading tables and strings was inlined. When restoring everything, the capacity of the array is reserved first, and strings are checked for validity as they are converted to `str`.
- `cpp.sorted.*` in C++ verifies the structure of the whole buffer with `VerifySnapshotBuffer` and checks the order with `std::is_sorted`. For lookups only, it uses the `LookupByKey` generated from the same schema with `(key)` added to the key. Writing uses the original schema. The C++ side does not check UTF-8.

### The effect of inlining

Medians of 60 pairs, with the Blood versions before and after the change in one executable and run in alternating order. Measured separately from `just flat-bench`, with 10,000 entries and 64-byte values. Looking up 64 keys including the check went from 71.33 to 45.43 µs with 8-byte keys, and from 92.81 to 65.74 µs with 256-byte keys. In both cases all 60 pairs got faster.

### For reference: the effect of not checking keys again, before inlining

Medians of 60 pairs (µs), with the versions before and after the change in one executable and run in alternating order. 10,000 entries, 64-byte values. The 256-byte keys are the 8-byte serial numbers followed by 248 bytes of the same character. Every lookup finds its key. Each column was measured separately.

| Key length | Checking all keys only | Checking, and looking up 64 keys | Looking up 64 keys after the check |
|---:|---:|---:|---:|
| 8 B | 62.97 → 64.24 | 72.18 → 69.30 | 8.52 → 3.92 |
| 256 B | 88.54 → 92.33 | 100.39 → 95.42 | 11.94 → 4.35 |

Because it looks for a key position shared by all rows, the first check takes about 2–4% longer. When the view is reused, all 60 pairs got faster with both key lengths. Checking again where a key points, its terminator and its UTF-8 is skipped. A value that is found is checked every time.

That implementation was also compared separately with `LookupByKey` of the official C++ version: 10,000 entries, distinct 8-byte ASCII keys, the same 64 keys, medians of 60 batches. A lookup after the check took 4.45 µs in Blood and 6.77 µs in C++. Including the check, it took 75.52 µs in Blood and 61.31 µs in C++. C++ checks the structure of the whole buffer and the order. Blood checks the UTF-8 of all the keys and the order, and values only in rows that match. The comparison before and after the change and the one with C++ each used their own executable, and were measured independently of `just flat-bench` above.

## Conditions of the comparison

- [The comparison script](compare.py) makes keys that are serial numbers and ASCII values that end in a serial number. Making the input, compiling, starting up and file I/O are not measured. Every write gets a new buffer.
- [Blood](flat.blood) is built with `--release --opt 3`. `flat` uses the generated reading and writing and the hand-written `open` and `lookup`. A lookup checks the range and the UTF-8 of the keys it passes and of the value that matches. `json` restores everything with `std.Json` before searching. `parsed` searches an array that has already been restored.
- [C++](flat.cpp) uses `-O3 -DNDEBUG` and [the official Object API and verifier](https://flatbuffers.dev/languages/cpp/). `cpp.first`, `cpp.last` and `cpp.decode` verify the whole buffer on every read, and restoring everything also runs `UnPack`. `verified` searches a buffer that was verified beforehand. Blood and C++ differ in how much they verify, in how they check strings, and in the data structures they restore to.
- Both FlatBuffers readers are given the same buffer made by Blood. Before measuring, the result of a round trip is compared for each. Each batch consumes the lengths of the results or the values it got, and the last result is compared.
- Blood uses `std.perf.Bencher` and C++ uses `steady_clock`, and both adjust the number of repetitions to aim at about 5 ms. After 3 batches of warm-up, 15 batches are measured. The order Blood → C++ → C++ → Blood is run twice.

## Layout specialised at compile time

The generated versions before and after the change were put in one executable, and each wrote 1,000 entries with 64-byte values 256 times. In all 60 pairs, run in alternating order, the specialised version was faster, and the output bytes were the same. The median went from 14.76 µs to 11.61 µs, and the median of the time ratio within each pair was 0.784. Comparisons before and after a change, including the one with the hand-written version below, were measured separately from `just flat-bench`.

## For reference: the generated version before specialisation, and the hand-written version

The code from before `@derive` was introduced was put in a temporary package and measured in the same executable as the generated version. 1,000 entries with 64-byte values, 60 pairs with the order reversed each time. The output was the same byte for byte.

| Operation | Median, hand-written | Median, generated | Median time ratio within pairs (generated ÷ hand-written) |
|---|---:|---:|---:|
| Writing | 10.63 µs | 13.82 µs | 1.31 |
| Restoring everything | 39.21 µs | 39.21 µs | 1.00 |

This is a separate measurement: `just flat-bench` covers only the current implementation. The hand-written version was faster at writing in 59 of the 60 pairs. For restoring everything, the middle 50% of the time ratios were 0.985–1.019.
