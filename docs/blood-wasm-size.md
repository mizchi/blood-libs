# How small can WebAssembly from Blood get?

Measured in December 2026 with Blood 0.0.23, Clang and LLD 18.1.3 and Binaryen 134, on x86-64 Linux.

**In short.** The right flags take away almost half of a default release build. From there, eight sample programs go from 103,050 to 68,663 bytes (−33%) when the standard library uses short loops in place of long unrolled ones. That needs no change to the programs or to the compiler, and costs up to 40% more time on long input. With a smaller allocator and simpler traps they would reach 55,117 bytes (−47%). These last two are changes to the compiler, and each gives something up.

Contents: [today](#what-you-can-do-today), [the standard library](#a-smaller-standard-library), [the runtime](#a-smaller-runtime), [what did not help](#what-did-not-help), [measuring again](#measuring-again), [what is not known](#what-is-not-known)

## What you can do today

Build with `--release --opt z --lto full`, then run `wasm-opt -Oz --converge`. Bytes of the `.wasm`:

| | Eight samples | [`checker.wasm`](../web/model/README.md) | `kv.wasm` |
| --- | ---: | ---: | ---: |
| `--release` | 189,296 | | |
| `--release --opt z` | 141,705 | 55,485 | 343,546 |
| `--release --opt z --lto full` | 119,891 | 46,600 | 309,000 |
| The same, then `wasm-opt` | 103,050 | 40,558 | 275,614 |

`--lto full` was missing in the `justfile` of this repository, so `checker.wasm` and `kv.wasm` are now 16% and 10% smaller. More about what a program itself can do is in [the guide](using-blood.md#make-webassembly-small).

The samples are small on purpose, to show what a program pays for each thing it uses. Rust is there for scale, with `opt-level = "z"`, fat LTO, `panic = "abort"` and overflow checks. All numbers are after `wasm-opt`:

| Sample | What it does | Blood | Rust |
| --- | --- | ---: | ---: |
| `add` | Adds two numbers | 1,683 | 12,273 |
| `bytes` | Reads a slice | 1,753 | 12,223 |
| `upper` | Fills one `Vec` | 3,816 | 12,515 |
| `fmt` | Puts two numbers into a text | 9,659 | 14,336 |
| `map` | Counts words with a `Map` | 23,859 | 17,295 |
| `json` | Reads and writes a struct as JSON | 48,294 | 59,618 |
| `hello` | Prints a line (WASI) | 1,838 | 44,735 |
| `cat` | Counts the lines of standard input (WASI) | 12,148 | 47,342 |

Blood starts far smaller, because its allocator is 2 KB and it has no code for panic messages. `map` is where it falls behind: 6 KB more than Rust.

## A smaller standard library

**Where the bytes are.** The loops that scan bytes are written for speed. `find_non_ascii`, for one, has a loop for 256 bytes at a time, one for 64, and then single steps of 32, 16, 8 and fewer. `--opt z` cannot undo that, since to the compiler each step is a different piece of code. The steps of 32 bytes also cost twice on WebAssembly, where a vector has 16.

In `map`, checking UTF-8 and finding the separator took about 9 KB of 30 KB.

**What was tried.** [A patch](../bench/wasm_size/std.patch) gives a second, short version to about 30 functions in 14 files: one loop that takes 16 bytes at a time, and one for the rest. Numbers are written one digit at a time, and a `Map` looks for a key in one loop in place of two. After `wasm-opt`:

| Sample | Before | After | |
| --- | ---: | ---: | ---: |
| `add`, `bytes`, `upper`, `hello` | 9,090 | 9,090 | 0% |
| `fmt` | 9,659 | 5,638 | −42% |
| `map` | 23,859 | 13,411 | −44% |
| `json` | 48,294 | 29,526 | −39% |
| `cat` | 12,148 | 10,998 | −9% |
| **All eight** | 103,050 | 68,663 | −33% |
| All eight, with gzip | 49,319 | 35,619 | −28% |
| `checker.wasm` | 40,558 | 31,029 | −23% |
| `kv.wasm` | 275,614 | 248,814 | −10% |

`map` is now smaller than in Rust. A default release build gains as well: `map` goes from 42,662 to 24,455 bytes before `wasm-opt`, and `json` from 90,114 to 62,146.

**What it costs.** How many times as long it takes, on V8 in Node.js 22:

| Input | Time |
| --- | ---: |
| Short texts and small JSON, all samples but `fmt` | 0.85 to 1.05 |
| `map`: 200 KB of English | 1.0 |
| `map`: 270 KB of Japanese | 1.15 |
| `json`: 8,000 short strings | 1.2 |
| `json`: one string, 200 KB of English | 1.4 |
| `json`: one string, 110 KB of Japanese | 1.2 |
| `json`: a string with 24,000 escapes | 1.2 |
| `fmt`: large numbers | 1.2 |

**Keep one SIMD loop.** The first attempt had none, only byte by byte. It was another 2 KB smaller over all samples, and took 16 times as long on the JSON string of 200 KB. The one loop is worth its bytes.

**Is it correct?** The answers were the same for 2,000 calls with short inputs, a quarter of them damaged at random, and for all the long ones. The 629 tests that the standard library has for these files pass with the patch. The first attempt failed three of them. They were not wrong answers but broken promises: one allocation for `split`, at most five for the first entry of a `Map`, and no hashing for a lookup in an empty one.

**How it could be switched on.** The standard library already leaves out some code on WebAssembly with `std.os.target() is .Wasm`, in the readers that `@derive(std.Json)` writes. Used here, that needs no change to the compiler and works for every WebAssembly build. It gave the same sizes for `fmt`, `map` and `json`. To tie it to `--opt z`, the compiler would have to tell the library the level, which it doesn't do today.

## A smaller runtime

These were tried by editing the LLVM code that the compiler writes, on top of the smaller library. All eight samples together:

| | `.wasm` | `wasm-opt` | gzip |
| --- | ---: | ---: | ---: |
| Smaller library | 81,597 | 68,663 | 35,619 |
| And a smaller allocator | 72,226 | 60,453 | 31,232 |
| And every error is a plain `unreachable` | 63,687 | 55,117 | 28,053 |

- **Allocator.** A list of free blocks in order of address, joined again when they are freed, as in the book by Kernighan and Ritchie. It takes about 500 bytes in place of 2 KB. A program saves between 0.4 and 1.5 KB. Looking for a free block takes longer the more of them there are: `map` took 1.3 times as long on short texts. The one tried here ignores alignments above 16.
- **Traps.** Each check that can fail passes on the kind of the error and its place, and the runtime stores both. Without that, an error is only "unreachable". [`wasm_bind`](../pkgs/wasm_bind) reads them to throw a useful error, so this could only be an option.
- **Exports.** Every library exports `blood_alloc`, `blood_free` and the place of the last trap, so the allocator stays even if nothing uses it. A module that only takes numbers needs none of them. `add` would be 305 bytes in place of 1,938 without them, and 130 with plain traps as well. For the other samples it changes little or cannot be done, since the caller needs memory to pass a slice.

## What did not help

- **Other settings of `wasm-opt`** saved at most 0.6%.
- **Other levels of LTO and limits for inlining** changed nothing.
- **Overflow checks** are only about 1%. Leaving them out is not worth it.
- **Optimising the whole program once more for size**, before linking, saved 3% after `wasm-opt`.

## Measuring again

```sh
just wasm-size --blood-repo ../blood
```

This takes the standard library of 0.0.23 out of a clone of Blood, builds the samples with and without the patch, compares the answers and measures the times. It takes about a minute the first time. `--rust` adds the same programs in Rust, and `--tests` runs the tests of the changed library.

A workspace that lists `std` as its first member uses its own copy of the standard library, which is how a released compiler can build with a changed one.

The step from the smaller library to the smaller runtime is not part of the script.

## What is not known

- The speed was only measured on V8, not on Wasmtime or in other browsers.
- Only the tests of the changed files were run, not all tests of the standard library.
- With the switch on `std.os.target()`, native tests would no longer reach the short versions. They would have to be run once more with the switch forced on.
- `kv.wasm` gains less, because most of it is code this patch does not touch: BLAKE3 and SHA-256 with and without SIMD, `Map.shift_remove` once for each type (3.4 KB each), and the thread pool and file system in memory that it brings along.
