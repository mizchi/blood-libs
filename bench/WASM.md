# Measuring the Wasm runtime

```sh
just wasm-rt-bench '^shootout-'            # compare the runtimes on PATH with the same .wasm
just wasm-rt-bench --recorded --runs 101   # add the version tuned to the record of a first run
just wasm-rt-bench --first '^shootout-'    # compare the time of the first run with Wasmtime
just wasm-rt-bench-async                   # compare async calls and streams with Wasmtime
```

The `.wasm` files of [Sightglass](https://github.com/bytecodealliance/sightglass) (f0d2040) were used as they are. For the run time of 97 core programs and 5 components, the Blood version has the shortest geometric mean in every group. It beat Wasmtime and Wasmer in all but one of them, and WasmEdge, WAMR and WAVM in all but 4–10. The one is `hex-simd`, [which is still the fastest as a whole](#copies-and-zero-fills). The first run also finishes in about 1/4 of the time of Wasmtime for core programs and 1/7 for components. What is slow is building the optimised version.

Measured on an Intel Xeon 2.10 GHz (Emerald Rapids, virtual machine with 4 cores) with Linux 6.18, Clang 18.1.3 and Blood 0.0.23 on 26 December 2026. The compile times and the async calls are from the 24th and 25th, on another machine of the same kind but with Sapphire Rapids, so they cannot be compared with the rest. **These are results from this one machine only. AArch64 and macOS were not measured.** There it was only checked that the tests pass.

| Compared with | Version | Settings |
| --- | --- | --- |
| Wasmtime | 52.0.1 | Cranelift, `opt-level=2`, compiled in advance |
| Wasmer | 7.1.0 | Cranelift. The LLVM version was not measured |
| WasmEdge | 0.17.0 | LLVM AOT, `--optimize 3` |
| WAMR | 2.4.4 | LLVM AOT, `--opt-level=3` |
| WAVM | nightly | LLVM, compiled in advance |

## Run time

Geometric mean of the time taken, with the Blood version as 1. Above 1, the Blood version is faster. In parentheses is the number of programs in which the other was faster by more than 0.5%. The `.wasm` itself decides what is measured, and compiling and starting are not included. The Blood version here is what `compile` makes without a record of a first run.

The clock of this machine moves between 2.9 and 3.8 GHz, and another virtual machine on the same core can halve the speed. So the time was converted to clock cycles, by timing a chain of multiplications before and after each program: each waits for the result of the one before, so the number of cycles is known. Runs in which another loop next to it was slowed down, or the clock differed by more than 6% between before and after, were dropped. The runtimes took turns, and the median of the runs that were left is shown: 21 for components, 15 for most others and 9 for libsodium, but fewer for programs that take longer than 50 ms, down to 2. `just wasm-rt-bench` does not do this. It takes the minimum time, which moved by up to 20% here.

| Group | Programs | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Components | 5 | 1.69 (0/5) | — | — | — | — |
| shootout | 17 | 1.59 (0/17) | 1.57 (0/17) | 1.33 (1/17) | 1.20 (3/17) | 1.20 (4/17) |
| Applications | 14 | 1.50 (0/14) | 1.55 (0/14) | 1.66 (1/14) | 1.24 (1/14) | 1.27 (2/14) |
| SIMD | 6 | 1.49 (1/6) | 1.51 (1/6) | 1.23 (1/6) | 1.27 (1/6) | 1.13 (1/6) |
| libsodium | 60 | 1.98 (0/60) | 1.95 (0/60) | 1.67 (1/60) | 1.47 (5/60) | 1.44 (0/60) |
| All core programs | 97 | 1.80 (1/97) | 1.79 (1/97) | 1.57 (4/97) | 1.37 (10/97) | 1.35 (7/97) |

Wasmtime was the only one of the others that supports the Component Model.

Earlier versions of this table are not comparable. They were measured on another CPU, and with a loop whose speed depended on where it was placed in memory. For example, Wasmtime takes twice as many cycles in `shootout-keccak` as it did there.

Leaving out cryptography, the difference from the 3 that use LLVM is small. For the 14 applications it is around 1.25 times against WAMR and WAVM, and 1.17 and 1.18 times without `rust-compression`. After `hex-simd`, the largest losses are `shootout-base64` (WAMR takes 0.88 times as long) and `core1`, `core2` and `core5` of libsodium (WAMR, 0.94). All others are within 4%.

The large differences in the public-key cryptography of libsodium, in `ed25519` and in `blind-sig` come from finding 128-bit multiplications and replacing them with a single instruction of the CPU. If the same code used wide arithmetic of Wasm, the difference would shrink in runtimes that support it.

<details><summary>Results for each program (million clock cycles, and the time taken by the others as a ratio)</summary>

| Benchmark | blood, Mcycles | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cm-online-stats | 28.69 | 1.43 | — | — | — | — |
| rust-template | 18.51 | 1.80 | — | — | — | — |
| rust-wasmprinter | 20.00 | 1.94 | — | — | — | — |
| rust-wat | 17.07 | 1.81 | — | — | — | — |
| wat-bytecode-interp | 12.62 | 1.49 | — | — | — | — |
| shootout-base64 | 8.61 | 1.10 | 1.15 | 0.98 | 0.88 | 0.96 |
| shootout-ctype | 11.02 | 1.38 | 1.45 | 1.25 | 1.33 | 1.14 |
| shootout-ed25519 | 4.26 | 3.75 | 3.67 | 2.71 | 2.61 | 2.65 |
| shootout-fib2 | 21.42 | 1.27 | 1.25 | 1.01 | 0.99 | 1.21 |
| shootout-gimli | 4.19 | 2.99 | 2.92 | 2.51 | 1.00 | 2.39 |
| shootout-heapsort | 39.29 | 1.13 | 1.17 | 1.02 | 1.02 | 0.99 |
| shootout-keccak | 11.27 | 3.64 | 2.74 | 1.01 | 1.01 | 1.00 |
| shootout-matrix | 16.44 | 1.73 | 1.73 | 1.04 | 1.84 | 0.99 |
| shootout-memmove | 544.24 | 1.25 | 1.21 | 1.52 | 1.16 | 1.14 |
| shootout-minicsv | 8.82 | 2.76 | 2.63 | 1.75 | 1.28 | 1.31 |
| shootout-random | 157.51 | 1.10 | 1.09 | 1.00 | 0.99 | 0.99 |
| shootout-ratelimit | 10.58 | 1.18 | 1.25 | 3.00 | 1.16 | 1.17 |
| shootout-seqhash | 12.68 | 1.10 | 1.07 | 1.05 | 1.11 | 1.04 |
| shootout-sieve | 10.16 | 1.98 | 2.12 | 1.05 | 1.32 | 1.05 |
| shootout-switch | 1.56 | 1.18 | 1.16 | 1.12 | 1.09 | 1.03 |
| shootout-xblabla20 | 10.44 | 1.18 | 1.18 | 1.33 | 1.12 | 1.09 |
| shootout-xchacha20 | 9.69 | 1.28 | 1.27 | 1.05 | 1.25 | 1.23 |
| blake3-scalar | 13.39 | 1.08 | 1.09 | 1.07 | 1.02 | 1.04 |
| bz2 | 20.77 | 1.07 | 1.11 | 1.04 | 1.08 | 0.99 |
| gcc-loops | 7.62 | 1.42 | 1.46 | 1.21 | 1.05 | 1.30 |
| hashset | 29.55 | 1.17 | 1.23 | 1.13 | 1.09 | 1.16 |
| quicksort | 47.49 | 1.00 | 1.13 | 0.97 | 0.96 | 0.98 |
| regex | 13.49 | 1.38 | 1.66 | 1.17 | 1.21 | 1.07 |
| richards | 20.58 | 1.66 | 1.57 | 3.99 | 1.13 | 1.30 |
| rust-compression | 13.35 | 3.35 | 3.52 | 3.20 | 2.71 | 3.16 |
| rust-html-rewriter | 19.22 | 1.74 | 1.70 | 2.59 | 1.34 | 1.21 |
| rust-json | 15.12 | 1.49 | 1.55 | 1.41 | 1.36 | 1.30 |
| rust-protobuf | 35.15 | 1.39 | 1.40 | 1.53 | 1.37 | 1.40 |
| sqlite3 | 54.55 | 1.62 | 1.68 | 1.78 | 1.20 | 1.20 |
| tinygo-json | 11.92 | 2.10 | 2.22 | 3.72 | 1.28 | 1.35 |
| tinygo-regex | 14.83 | 1.67 | 1.55 | 1.47 | 1.17 | 1.14 |
| blake3-simd | 11.02 | 1.51 | 1.49 | 1.01 | 1.04 | 1.03 |
| blind-sig | 7.44 | 5.90 | 5.65 | 2.31 | 2.56 | 2.34 |
| hex-simd | 44.12 | 0.63 | 0.62 | 0.60 | 0.58 | 0.61 |
| intgemm-simd | 13.76 | 1.21 | 1.32 | 1.53 | 1.92 | 1.12 |
| meshoptimizer | 14.22 | 1.17 | 1.21 | 1.12 | 1.13 | 1.09 |
| pulldown-cmark | 22.48 | 1.38 | 1.41 | 1.43 | 1.22 | 1.18 |

Some of libsodium.

| Benchmark | blood, Mcycles | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box_easy | 3.58 | 4.25 | 4.22 | 2.46 | 2.85 | 2.38 |
| scalarmult | 3.96 | 4.26 | 4.18 | 2.45 | 2.77 | 2.38 |
| sign | 593.17 | 3.82 | 3.82 | 2.33 | 2.47 | 2.28 |
| onetimeauth7 | 8.67 | 2.57 | 2.53 | 1.76 | 1.72 | 1.53 |
| aead_chacha20poly1305 | 7.47 | 2.09 | 2.27 | 2.71 | 1.51 | 1.53 |
| hash | 8.75 | 1.25 | 1.24 | 1.43 | 1.14 | 1.08 |
| pwhash_argon2id | 1129.22 | 1.29 | 1.29 | 1.19 | 1.00 | 1.01 |
| stream2 | 115.52 | 1.10 | 1.10 | 1.12 | 1.08 | 1.09 |
| siphashx24 | 11.72 | 1.04 | 1.03 | 1.05 | 1.10 | 1.02 |

</details>

### Compared with native C

17 of the shootout programs were compiled directly with `-O3` of the same Clang, and compared with the faster of the builds with and without `-march=native`. The Blood version took 1.01 times as long in the geometric mean. It is slower in `ed25519` (1.67 times), `matrix` (1.41), `ctype` (1.35), `seqhash` (1.24) and `keccak` (1.17), and faster in `gimli` (0.57 times), `minicsv` (0.72), `xchacha20` (0.84) and `xblabla20` (0.87). The difference that remains in `ed25519` is because the results of the products go through Wasm memory.

### After a first run

On x86-64, `run` records which way the branches went in the first run and tunes the optimised version to it. Ratio of the time taken to the same version without a record (geometric mean), in clock cycles, measured apart from the tables above.

| Group | Programs | Ratio | Best | Worst |
| --- | ---: | ---: | ---: | ---: |
| Components | 5 | 0.91 | 0.81 | 1.01 |
| shootout | 17 | 1.01 | 0.94 | 1.16 |
| Applications | 14 | 0.94 | 0.80 | 1.02 |
| SIMD | 6 | 0.99 | 0.97 | 1.02 |

It helps programs with many branches: `tinygo-json` takes 0.80 times as long, `rust-wasmprinter` 0.81, `tinygo-regex` 0.83, `rust-html-rewriter` 0.87, `rust-wat` and `wat-bytecode-interp` 0.90. Most small loops do not change. `shootout-ed25519` is 16% slower, `shootout-fib2` 14% and `shootout-minicsv` 8%. For 15 programs of libsodium the ratio was 0.99 with an earlier version.

An earlier change to the versions with a record was to give Clang only the functions that were busy in the first run and to keep the [first-run machine code](../pkgs/wasm/README.md#how-it-works) for the others. Over 41 programs they take 1.005 times as long as before, which is within what repeated measurements differ by.

Each program was recorded and measured with the same input, so this is the best case. With another input, the record fits less well.

### Copies and zero fills

`memory.copy` of up to 32 bytes is done in place, and `memory.fill` with 0 of 1 MiB or more [skips pages that were never touched](../pkgs/wasm/README.md#how-it-works). On x86-64 Linux the executable also brings its own small libc, which starts faster and has its own `memmove`. Compared with the version before, in turns, in clock cycles of the measured part:

| Program | Ratio |
| --- | ---: |
| rust-compression | 0.40 |
| shootout-memmove | 0.89 |
| tinygo-json | 0.90 |
| rust-html-rewriter | 0.97 |
| rust-wasmprinter | 0.97 |
| The other 36 | 0.98–1.04 |
| hex-simd | 1.77 |

`rust-compression` allocates large tables, clears them and uses little of them. `hex-simd` clears its memory before the measured part and then writes to it. The clearing is skipped now, so the kernel prepares the pages when the program first writes to them, which is inside the measured part. As a whole the program got shorter. Time from start to end (ms, minimum of 31 runs):

| Program | blood | Before | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hex-simd | 38 | 42 | 72 | 83 | 56 | 54 | 97 |
| rust-compression | 6 | 13 | 22 | 26 | 24 | 26 | 77 |

Over 41 programs the time from start to end is 0.88 times what it was, in the geometric mean, and none got longer by more than 0.5%. Most of that is the start, which takes 0.5 ms less. Outside a virtual machine, where `cpuid` is fast, the start should gain less. That was not measured.

## The first run

Time from being given a new `.wasm` until the program ends (ms). Minimum of 33 runs, in turns, in three rounds a few minutes apart. The first column is what `run` does by default: it records the run and starts the background work. The background Clang was made to fail at once, so that it does not disturb the next measurement. Wasmtime compiles on 4 cores and does not use its cache. Winch is a compiler in Wasmtime that is made to translate quickly.

| Program | blood | Without recording | Wasmtime | Wasmtime (Winch) |
| --- | ---: | ---: | ---: | ---: |
| shootout-switch | 6 | 5 | 26 | 11 |
| shootout-fib2 | 11 | 10 | 34 | 21 |
| shootout-random | 58 | 57 | 85 | 94 |
| rust-json | 17 | 15 | 79 | 43 |
| rust-protobuf | 26 | 25 | 71 | 52 |
| regex | 16 | 14 | 176 | 60 |
| tinygo-json | 18 | 16 | 234 | 44 |
| sqlite3 | 43 | 40 | 391 | 168 |
| blake3-simd | 13 | 14 | 37 | 27 |
| **Total of 37** | 848 | 809 | 3,288 | 1,747 |

It is faster than Cranelift and Winch in all 37 programs. The difference is smallest where a program computes for a long time, because the speed of the resulting code then matters more than the speed of translating. Recording makes the first run about 5% longer. `sqlite3`, the largest, takes 3 ms longer.

For components it is faster than Wasmtime in all 5.

| Components | blood | Without recording | Wasmtime |
| --- | ---: | ---: | ---: |
| cm-online-stats | 14 | 13 | 28 |
| rust-template | 23 | 21 | 225 |
| rust-wasmprinter | 22 | 19 | 166 |
| rust-wat | 20 | 18 | 182 |
| wat-bytecode-interp | 10 | 9 | 17 |
| **Total of 5** | 89 | 80 | 618 |

The version before this took 905 ms for the 37 programs and 93 ms for the 5 components in the same rounds, so the first run now takes about 6% less. Of the 57 ms, `shootout-memmove` makes up 23 and `rust-compression` 9. The median program gains 0.65 ms, mostly from the faster start. Mapping the machine code from its file instead of copying it, hashing large inputs on all cores and taking fewer steps to translate had shortened it by 5% before that. Most of the total is spent running the programs.

An earlier version built the first run with `-O0` of Clang. It took 14,034 ms for the 37 programs.

These tables do not include the time to build the base. When there is no base, that is, once right after installing or after updating Clang or the translator, it takes 0.9 seconds for core programs, 1.3 seconds for components and 2.4 seconds for components that use WASI 0.3. 0.25 seconds of that is the small libc, which is compiled once for all of them.

### Speed of the first-run code

Ratio of the time taken, comparing only the measured part (geometric mean), in clock cycles. Median of 15 runs each, in turns.

| Group | Ratio to the optimised version | Largest | Ratio to Wasmtime |
| --- | ---: | ---: | ---: |
| shootout | 1.25 | 2.52 | 0.78 |
| Applications | 1.19 | 1.63 | 0.79 |
| SIMD | 1.20 | 1.73 | 0.80 |
| Components | 1.33 | 1.47 | 0.78 |

This translation has no optimising stage, yet the code takes about 0.8 times as long as code optimised by Cranelift. The largest difference is in `shootout-gimli`. Local variables move into free registers while a loop that makes no calls runs. This took `blind-sig` from 3.00 to 1.82 times the optimised version and `rust-json` from 1.48 to 1.37, measured in turns with the version before it. For most other programs the difference is within the noise.

Finding last reads, writing to the frame later, rotating lanes in one instruction and aligning loops took another 3.5% off the geometric mean of these 42 programs, again measured in turns. `blake3-simd` takes 29% less time, and `rust-template`, `shootout-sieve`, `rust-json`, `sqlite3`, `rust-html-rewriter` and `rust-wasmprinter` 8–10% less. `quicksort` and `shootout-minicsv` got 6–7% slower. `shootout-gimli` did not change: it has more than 25 values in use at once, more than there are registers, and the optimised version keeps them in vectors. The total time of the first run did not change either, because translating now takes about 11% more instructions and these programs are short.

From the second run on, the optimised version is used. The time outside the measured part is 0.6 ms for the Blood version, where it was 1.1 ms before, 5.2 ms for Wasmtime, 6.5 ms for WasmEdge, 7.4 ms for Wasmer, 11.4 ms for WAMR and 44.2 ms for WAVM (minimum for the same precompiled program). With `run`, finding the version in the cache adds 1.2 ms.

## Compile time

Total seconds to build the optimised versions, measured on the earlier machine. The programs were compiled one at a time. The Blood version uses 4 cores within one program.

| Group | blood | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Components | 26.4 | 0.6 | — | — | — | — |
| shootout | 16.2 | 0.5 | 0.7 | 19.8 | 22.2 | 17.6 |
| Applications | 50.3 | 1.8 | 2.0 | 143.5 | 176.3 | 146.4 |
| SIMD | 8.7 | 0.4 | 0.4 | 19.5 | 24.1 | 20.7 |
| libsodium | 58.4 | 2.4 | 2.7 | 99.8 | 117.2 | 101.1 |

`run` builds the optimised version in the background with the record of the first run. That takes less time, because only the busy functions go to Clang. Total seconds, the shorter of two builds with a record, in turns with the version before it, and one build without.

| Group | Programs | Without a record | With a record | With a record, before |
| --- | ---: | ---: | ---: | ---: |
| Components | 5 | 18.6 | 10.2 | 10.5 |
| shootout | 17 | 14.8 | 7.3 | 10.9 |
| Applications | 14 | 49.5 | 19.5 | 31.2 |
| SIMD | 6 | 8.6 | 3.5 | 5.5 |
| **Total** | 42 | 91.5 | 40.6 | 58.0 |

The CPU time with a record went from 165 to 87 seconds. A small core module now takes 0.1 seconds, where it took 0.3, because the C of the WASI host is compiled once and kept. That first compilation takes another 0.5 seconds and is not included. The small libc is compiled once and kept in the same way. Building the 42 programs with a record took the same time with and without it (47.7 and 47.5 seconds on the new machine). Components still compile their host every time. What remains is mostly spent waiting for the largest function of a program, which cannot be split.

The gain is largest in large programs, where a run uses few of the functions. Time of the first run (ms, minimum of 7, in turns, measured like [the first runs above](#the-first-run)) and of building the optimised version with its record (seconds, one build each, on the earlier machine):

| Program | `.wasm` | First run: blood | Wasmtime | Wasmtime (Winch) | Build with a record | Before |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| spidermonkey-json | 6.9 MB | 106 | 2,307 | 574 | 5.9 | 32.6 |
| starlingmonkey-json | 11.4 MB | 132 | 3,088 | 777 | 4.3 | 48.2 |
| tract-onnx-image-classification | 25.8 MB | 600 | 4,240 | 1,840 | 11.1 | 53.6 |

In clock cycles the two versions differ by 2% in `spidermonkey-json`, where the new one is slower, and by less than 1% in the others.

Splitting the work and running it in parallel brought the Blood version down to about half. There is less optimisation across the split, which made `tinygo-json` 7% slower. The others are within 3%.

## Async calls

Time per call between two components (ns).

| Operation | Before | blood | Wasmtime | Ratio |
| --- | ---: | ---: | ---: | ---: |
| Call an `async` function that returns on the spot | 86 | 13 | 2,071 | 160 |
| The callee yields once, then returns | 205 | 47 | 3,706 | 79 |
| Pass 64 KiB through a `stream<u8>` | 1,507 | 1,439 | 2,685 | 1.9 |

A callee that cannot wait on the way runs directly on the stack of the caller, and its working area is reused. Synchronous calls whose arguments and results are only numbers are inlined by Clang and disappear. Almost all of the time for streams is copying memory, which leaves little to gain.

## What was left out

- In `noop`, `shootout-nestedloop` and `shootout-ackermann`, optimisation removes the work or folds it together.
- 11 programs of libsodium choose lengths and numbers of repetitions at random, so the amount of work changes every time.
- In `libsodium-box8`, the test itself fails once in several hundred runs. When it corrupts 1 byte of the ciphertext at random, the byte can come out the same as before. With the random numbers fixed, Wasmtime failed with the same seed too.
- Programs that use GC or exceptions (such as `hoot`, `splay` and `dart-deltablue`), and `image-classification`, which uses `wasi-nn`, cannot be translated.
- `spidermonkey` other than `json`, StarlingMonkey and Tract are not in the comparison of run times. The optimising compilation without a record is heavy: `spidermonkey-json` took 64 seconds, StarlingMonkey 84 and Tract 112.

[A comparison article from 2026](https://00f.net/2026/06/23/webassembly-runtimes-2026/) compares the runtimes with libsodium. The machine and the versions are different, so its numbers cannot be compared directly with the tables above.
