# Measuring the Wasm runtime

```sh
just wasm-rt-bench '^shootout-'            # compare the runtimes on PATH with the same .wasm
just wasm-rt-bench --recorded --runs 101   # add the version tuned to the record of a first run
just wasm-rt-bench --first '^shootout-'    # compare the time of the first run with Wasmtime
just wasm-rt-bench-async                   # compare async calls and streams with Wasmtime
```

The `.wasm` files of [Sightglass](https://github.com/bytecodealliance/sightglass) (f0d2040) were used as they are. For the run time of 95 core programs and 5 components, the Blood version has the shortest geometric mean in every group. It beat Wasmtime and Wasmer in all of them, and WasmEdge, WAMR and WAVM in all but 2–6. The first run also finishes in less than 1/3 of the time of Wasmtime for core programs and about 1/7 for components. What is slow is building the optimised version.

Measured on an Intel Xeon 2.10 GHz (Sapphire Rapids, virtual machine with 4 cores) with Linux 6.18, Clang 18.1.3 and Blood 0.0.23 on 25 December 2026. The table of compile times and the async calls are from the 24th, with Blood 0.0.22. **These are results from this one machine only. AArch64 and macOS were not measured.** There it was only checked that the tests pass.

| Compared with | Version | Settings |
| --- | --- | --- |
| Wasmtime | 52.0.1 | Cranelift, `opt-level=2`, compiled in advance |
| Wasmer | 7.1.0 | Cranelift. The LLVM version was not measured |
| WasmEdge | 0.17.0 | LLVM AOT, `--optimize 3` |
| WAMR | 2.4.4 | LLVM AOT, `--opt-level=3` |
| WAVM | nightly | LLVM, compiled in advance |

## Run time

Geometric mean of the time taken, with the Blood version as 1. Above 1, the Blood version is faster. In parentheses is the number of programs in which the other was faster by more than 0.5%. The `.wasm` itself decides what is measured, and compiling and starting are not included. The Blood version here is what `compile` makes without a record of a first run.

The clock of this machine moves between 2.9 and 3.8 GHz, and another virtual machine on the same core can halve the speed. So the time was converted to clock cycles, with a short loop of known length run before and after each program. Runs in which that loop was slowed down, or differed by more than 6% between before and after, were dropped. The runtimes took turns, and the median of the runs that were left is shown: 21 for components, 15 for most others and 9 for libsodium, but fewer for programs that take longer than 50 ms, down to 3. `just wasm-rt-bench` does not do this. It takes the minimum time, which moved by up to 20% here.

| Group | Programs | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Components | 5 | 1.65 (0/5) | — | — | — | — |
| shootout | 17 | 1.54 (0/17) | 1.53 (0/17) | 1.32 (2/17) | 1.18 (2/17) | 1.20 (2/17) |
| Applications | 14 | 1.36 (0/14) | 1.40 (0/14) | 1.55 (0/14) | 1.16 (1/14) | 1.16 (2/14) |
| SIMD | 6 | 1.63 (0/6) | 1.67 (0/6) | 1.38 (0/6) | 1.40 (0/6) | 1.29 (0/6) |
| libsodium | 58 | 2.06 (0/58) | 2.13 (0/58) | 1.68 (0/58) | 1.53 (3/58) | 1.55 (0/58) |
| All core programs | 95 | 1.81 (0/95) | 1.86 (0/95) | 1.57 (2/95) | 1.39 (6/95) | 1.40 (4/95) |

Wasmtime was the only one of the others that supports the Component Model. `core_ristretto255` and `pwhash_scrypt` of libsodium are left out: they run so long that too few undisturbed runs were left.

Leaving out cryptography, the difference from the 3 that use LLVM is small. For the 14 applications it is around 1.16 times against WAMR and WAVM. The largest losses are `shootout-base64` (WAMR takes 0.88 times as long) and `shootout-fib2` (WAMR, 0.93). All others are within 6%.

The large differences in the public-key cryptography of libsodium, in `ed25519` and in `blind-sig` come from finding 128-bit multiplications and replacing them with a single instruction of the CPU. If the same code used wide arithmetic of Wasm, the difference would shrink in runtimes that support it.

<details><summary>Results for each program (million clock cycles, and the time taken by the others as a ratio)</summary>

| Benchmark | blood, Mcycles | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cm-online-stats | 29.20 | 1.38 | — | — | — | — |
| rust-template | 18.18 | 1.74 | — | — | — | — |
| rust-wasmprinter | 18.30 | 2.08 | — | — | — | — |
| rust-wat | 16.75 | 1.80 | — | — | — | — |
| wat-bytecode-interp | 12.37 | 1.37 | — | — | — | — |
| shootout-base64 | 8.50 | 1.13 | 1.14 | 0.95 | 0.88 | 0.94 |
| shootout-ctype | 10.72 | 1.40 | 1.48 | 1.26 | 1.37 | 1.16 |
| shootout-ed25519 | 3.92 | 3.67 | 3.57 | 2.61 | 2.47 | 2.45 |
| shootout-fib2 | 18.12 | 1.46 | 1.40 | 1.16 | 0.93 | 1.39 |
| shootout-gimli | 4.17 | 2.95 | 2.94 | 2.22 | 1.00 | 2.37 |
| shootout-heapsort | 38.44 | 1.08 | 1.15 | 0.99 | 1.00 | 0.97 |
| shootout-keccak | 10.11 | 1.92 | 1.44 | 1.01 | 1.04 | 1.01 |
| shootout-matrix | 15.98 | 1.74 | 1.75 | 1.09 | 1.85 | 1.02 |
| shootout-memmove | 589.06 | 1.13 | 1.15 | 1.36 | 1.08 | 1.03 |
| shootout-minicsv | 7.86 | 2.98 | 2.99 | 1.86 | 1.37 | 1.42 |
| shootout-random | 151.57 | 1.11 | 1.10 | 1.01 | 1.01 | 1.01 |
| shootout-ratelimit | 10.18 | 1.19 | 1.25 | 2.88 | 1.17 | 1.16 |
| shootout-seqhash | 12.47 | 1.11 | 1.09 | 1.06 | 1.12 | 1.05 |
| shootout-sieve | 10.25 | 1.94 | 2.08 | 1.07 | 1.04 | 1.08 |
| shootout-switch | 1.57 | 1.18 | 1.18 | 1.14 | 1.10 | 1.00 |
| shootout-xblabla20 | 10.21 | 1.19 | 1.24 | 1.33 | 1.15 | 1.10 |
| shootout-xchacha20 | 9.57 | 1.26 | 1.26 | 1.02 | 1.27 | 1.20 |
| blake3-scalar | 13.27 | 1.08 | 1.07 | 1.11 | 1.06 | 1.11 |
| bz2 | 20.04 | 1.07 | 1.13 | 1.05 | 1.09 | 0.99 |
| gcc-loops | 7.57 | 1.41 | 1.46 | 1.22 | 1.04 | 1.38 |
| hashset | 27.90 | 1.20 | 1.27 | 1.16 | 1.11 | 1.17 |
| quicksort | 45.68 | 1.02 | 1.13 | 1.10 | 0.98 | 0.97 |
| regex | 12.59 | 1.36 | 1.75 | 1.25 | 1.25 | 1.13 |
| richards | 19.67 | 1.69 | 1.58 | 3.88 | 1.14 | 1.30 |
| rust-compression | 34.52 | 1.17 | 1.20 | 1.26 | 1.14 | 1.23 |
| rust-html-rewriter | 18.15 | 1.75 | 1.71 | 2.71 | 1.46 | 1.20 |
| rust-json | 16.70 | 1.37 | 1.40 | 1.34 | 1.27 | 1.24 |
| rust-protobuf | 39.79 | 1.24 | 1.22 | 1.32 | 1.19 | 1.21 |
| sqlite3 | 52.07 | 1.56 | 1.63 | 1.73 | 1.18 | 1.18 |
| tinygo-json | 12.79 | 1.82 | 1.80 | 3.23 | 1.16 | 1.16 |
| tinygo-regex | 14.35 | 1.72 | 1.58 | 1.51 | 1.16 | 1.11 |
| blake3-simd | 11.35 | 1.50 | 1.50 | 1.07 | 1.08 | 1.08 |
| blind-sig | 7.30 | 5.59 | 5.53 | 2.35 | 2.55 | 2.33 |
| hex-simd | 23.17 | 1.13 | 1.17 | 1.10 | 1.11 | 1.26 |
| intgemm-simd | 14.36 | 1.21 | 1.31 | 1.53 | 1.84 | 1.15 |
| meshoptimizer | 13.97 | 1.26 | 1.21 | 1.19 | 1.12 | 1.08 |
| pulldown-cmark | 23.10 | 1.33 | 1.39 | 1.38 | 1.19 | 1.15 |

Some of libsodium.

| Benchmark | blood, Mcycles | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box_easy | 3.65 | 3.91 | 3.88 | 2.34 | 2.76 | 2.26 |
| scalarmult | 3.89 | 3.96 | 3.86 | 2.40 | 2.81 | 2.25 |
| sign | 599.70 | 3.54 | 3.80 | 2.30 | 2.46 | 2.34 |
| onetimeauth7 | 8.40 | 2.53 | 2.58 | 1.76 | 1.72 | 1.61 |
| aead_chacha20poly1305 | 7.39 | 2.25 | 3.10 | 2.80 | 1.56 | 1.89 |
| hash | 8.73 | 1.45 | 1.52 | 1.51 | 1.31 | 1.45 |
| pwhash_argon2id | 1147.56 | 1.27 | 1.30 | 1.20 | 1.03 | 1.03 |
| stream2 | 113.28 | 1.10 | 1.10 | 1.11 | 1.08 | 1.11 |
| siphashx24 | 11.58 | 1.04 | 1.04 | 1.04 | 1.13 | 1.01 |

</details>

### Compared with native C

17 of the shootout programs were compiled directly with `-O3` of the same Clang, and compared with the faster of the builds with and without `-march=native`. The Blood version took 1.04 times as long in the geometric mean. It is slower in `ctype` (1.84 times), `ed25519` (1.58), `matrix` (1.38) and `seqhash` (1.23), and faster in `gimli` (0.57 times), `minicsv` (0.76) and `xchacha20` (0.83). The difference that remains in `ed25519` is because the results of the products go through Wasm memory.

### After a first run

On x86-64, `run` records which way the branches went in the first run and tunes the optimised version to it. Ratio of the time taken to the same version without a record (geometric mean), from the same measurement as above.

| Group | Programs | Ratio | Best | Worst |
| --- | ---: | ---: | ---: | ---: |
| Components | 5 | 0.91 | 0.84 | 1.00 |
| shootout | 17 | 1.00 | 0.93 | 1.08 |
| Applications | 14 | 0.94 | 0.80 | 1.03 |
| SIMD | 6 | 0.99 | 0.96 | 1.04 |

It helps programs with many branches: `tinygo-json` takes 0.80 times as long, `rust-wasmprinter` 0.84, `tinygo-regex` 0.85 and `rust-protobuf` 0.87. Most small loops do not change. `shootout-fib2` is 8% slower, `hex-simd` 4%, and `shootout-minicsv` and `bz2` 3%. For 15 programs of libsodium the ratio was 0.99 with an earlier version.

The last change to the optimised version was to how it packs code into SIMD registers and which loops it unrolls with a record ([described here](../pkgs/wasm/README.md#how-it-works)). Over 41 programs it takes 0.976 times as long with a record and 0.983 without. `shootout-xchacha20` takes 0.80 times as long, `shootout-ctype` 0.82, `blind-sig` 0.83, `rust-template` 0.90 and `shootout-minicsv` 0.91. The worst program takes 1.02 times as long.

Each program was recorded and measured with the same input, so this is the best case. With another input, the record fits less well.

## The first run

Time from being given a new `.wasm` until the program ends (ms). Minimum of 33 runs, in turns, in three rounds a few minutes apart. The first column is what `run` does by default: it records the run and starts the background work. The background Clang was made to fail at once, so that it does not disturb the next measurement. Wasmtime compiles on 4 cores and does not use its cache. Winch is a compiler in Wasmtime that is made to translate quickly.

| Program | blood | Without recording | Wasmtime | Wasmtime (Winch) |
| --- | ---: | ---: | ---: | ---: |
| shootout-switch | 7 | 6 | 32 | 14 |
| shootout-fib2 | 13 | 11 | 40 | 25 |
| shootout-random | 61 | 60 | 88 | 99 |
| rust-json | 24 | 21 | 98 | 51 |
| rust-protobuf | 34 | 33 | 87 | 70 |
| regex | 21 | 19 | 204 | 70 |
| tinygo-json | 23 | 19 | 258 | 51 |
| sqlite3 | 47 | 45 | 425 | 180 |
| blake3-simd | 18 | 17 | 44 | 35 |
| **Total of 37** | 1,024 | 977 | 3,761 | 2,003 |

It is faster than Cranelift and Winch in all 37 programs. The difference is smallest where a program computes for a long time, because the speed of the resulting code then matters more than the speed of translating. Recording makes the first run about 5% longer. `sqlite3`, the largest, takes 3 ms longer.

For components it is faster than Wasmtime in all 5.

| Components | blood | Without recording | Wasmtime |
| --- | ---: | ---: | ---: |
| cm-online-stats | 16 | 15 | 34 |
| rust-template | 27 | 25 | 255 |
| rust-wasmprinter | 27 | 24 | 183 |
| rust-wat | 23 | 22 | 214 |
| wat-bytecode-interp | 11 | 10 | 20 |
| **Total of 5** | 103 | 95 | 707 |

Mapping the machine code from its file instead of copying it, hashing large inputs on all cores and taking fewer steps to translate shortened the time before the program starts. The version before this took 1,079 ms for the 37 programs and 109 ms for the 5 components in the same rounds, so the first run now takes about 5% less. Most of the total is spent running the programs, which did not change.

An earlier version built the first run with `-O0` of Clang. It took 14,034 ms for the 37 programs.

These tables do not include the time to build the base. When there is no base, that is, once right after installing or after updating Clang or the translator, it takes 0.7–0.9 seconds for core programs and 1.1–1.3 seconds for components.

### Speed of the first-run code

Ratio of the time taken, comparing only the measured part (geometric mean). Minimum of 25 runs each, in turns.

| Group | Ratio to the optimised version | Largest | Ratio to Wasmtime |
| --- | ---: | ---: | ---: |
| shootout | 1.19 | 2.63 | 0.80 |
| Applications | 1.16 | 1.36 | 0.86 |
| SIMD | 1.20 | 1.77 | 0.75 |
| Components | 1.28 | 1.42 | 0.79 |

This translation has no optimising stage, yet the code runs about as fast as code optimised by Cranelift. The largest difference is in `shootout-gimli`. Local variables move into free registers while a loop that makes no calls runs. This took `blind-sig` from 3.00 to 1.82 times the optimised version and `rust-json` from 1.48 to 1.37, measured in turns with the version before it. For most other programs the difference is within the noise.

Finding last reads, writing to the frame later, rotating lanes in one instruction and aligning loops took another 3.5% off the geometric mean of these 42 programs, again measured in turns. `blake3-simd` takes 29% less time, and `rust-template`, `shootout-sieve`, `rust-json`, `sqlite3`, `rust-html-rewriter` and `rust-wasmprinter` 8–10% less. `quicksort` and `shootout-minicsv` got 6–7% slower. `shootout-gimli` did not change: it has more than 25 values in use at once, more than there are registers, and the optimised version keeps them in vectors. The total time of the first run did not change either, because translating now takes about 11% more instructions and these programs are short.

From the second run on, the optimised version is used. The time outside the measured part is 1.3 ms for the Blood version, 5.3 ms for Wasmtime, 6.0 ms for WasmEdge, 7.1 ms for Wasmer, 11.3 ms for WAMR and 44.6 ms for WAVM (minimum for the same precompiled program). With `run`, finding the version in the cache adds 1.3–1.7 ms.

## Compile time

Total seconds to build the optimised versions. The programs were compiled one at a time. The Blood version uses 4 cores within one program.

| Group | blood | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Components | 26.4 | 0.6 | — | — | — | — |
| shootout | 16.2 | 0.5 | 0.7 | 19.8 | 22.2 | 17.6 |
| Applications | 50.3 | 1.8 | 2.0 | 143.5 | 176.3 | 146.4 |
| SIMD | 8.7 | 0.4 | 0.4 | 19.5 | 24.1 | 20.7 |
| libsodium | 58.4 | 2.4 | 2.7 | 99.8 | 117.2 | 101.1 |

`run` builds the optimised version in the background with the record of the first run. That takes less time, because functions that hardly ran are compiled lightly. Total seconds, the shorter of two builds, in turns with the version before it.

| Group | Programs | Without a record | With a record | With a record, before |
| --- | ---: | ---: | ---: | ---: |
| Components | 5 | 18.6 | 11.8 | 49.6 |
| shootout | 17 | 15.7 | 12.0 | 20.0 |
| Applications | 14 | 48.9 | 35.4 | 46.6 |
| SIMD | 6 | 8.5 | 6.4 | 8.1 |
| **Total** | 42 | 91.8 | 65.6 | 124.3 |

The CPU time with a record went from 271 to 186 seconds. Most of the gain comes from compiling very large functions apart from the others, compiling the functions that make up the last 0.5% of the run lightly, where before only functions that never ran were, and splitting small programs too. A single program accounts for 33 of the 59 seconds saved: `rust-wat`, where loops were unrolled again and again inside one function. Without it, the total went from 88 to 62 seconds. The later change to SIMD packing and unrolling left the build with a record as it was (195 seconds of CPU time before and after, measured together) and made the one without a record 5% longer (261 to 273 seconds), most of it in `tinygo-json`. `rust-wat` also got faster to build without a record, which took the Components from 25.8 to 18.6 seconds; the first table was measured before that.

The versions built this way run as fast as before: the geometric mean of the 42 programs is 0.99 times that of the version before, both with and without a record. Aligning the heads of loops to 64 bytes made `shootout-fib2`, `shootout-minicsv` and `shootout-sieve` about 10% faster without a record. Without the alignment, `rust-json` would have become about 10% slower with a record, only because its code landed at other addresses. With a record, `rust-html-rewriter` and `shootout-heapsort` got 4% slower.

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
- `spidermonkey` other than `json`, StarlingMonkey and Tract were not measured. The optimising compilation is heavy: for StarlingMonkey, one program took about 4 minutes.

[A comparison article from 2026](https://00f.net/2026/06/23/webassembly-runtimes-2026/) compares the runtimes with libsodium. The machine and the versions are different, so its numbers cannot be compared directly with the tables above.
