# Measuring the Wasm runtime

```sh
just wasm-rt-bench '^shootout-'            # compare the runtimes on PATH with the same .wasm
just wasm-rt-bench --first '^shootout-'    # compare the time of the first run with Wasmtime
just wasm-rt-bench-async                   # compare async calls and streams with Wasmtime
```

The `.wasm` files of [Sightglass](https://github.com/bytecodealliance/sightglass) (f0d2040) were used as they are. For the run time of the 97 core programs and 5 components, the Blood version has the shortest geometric mean in every group. It beat Wasmtime and Wasmer in all of them, and WasmEdge, WAMR and WAVM in all but 4–8. The first run also finishes in about 1/3 of the time of Wasmtime for core programs and about 1/6 for components. What is slow is building the optimised version.

Measured on an Intel Xeon 2.10 GHz (Sapphire Rapids, virtual machine with 4 cores) with Linux 6.18, Blood 0.0.22 and Clang 18.1.3 on 24 December 2026 (the first run on the 25th). **These are results from this one machine only. AArch64 and macOS were not measured.** The first-run version for AArch64 was only checked to work, in an emulator.

| Compared with | Version | Settings |
| --- | --- | --- |
| Wasmtime | 52.0.1 | Cranelift, `opt-level=2`, compiled in advance |
| Wasmer | 7.1.0 | Cranelift. The LLVM version was not measured |
| WasmEdge | 0.17.0 | LLVM AOT, `--optimize 3` |
| WAMR | 2.4.4 | LLVM AOT, `--opt-level=3` |
| WAVM | nightly | LLVM, compiled in advance |

## Run time

Geometric mean of the time taken, with the Blood version as 1. Above 1, the Blood version is faster. In parentheses is the number of programs in which the other was faster. The `.wasm` itself decides what is measured, and compiling and starting are not included. The runtimes were run in turns 9 times (5 for libsodium, 11 for components), and the minimum was taken.

| Group | Programs | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Components | 5 | 1.61 (0/5) | — | — | — | — |
| shootout | 17 | 1.52 (0/17) | 1.50 (0/17) | 1.28 (3/17) | 1.15 (4/17) | 1.15 (5/17) |
| Applications | 14 | 1.33 (0/14) | 1.41 (0/14) | 1.46 (0/14) | 1.09 (2/14) | 1.11 (2/14) |
| SIMD | 6 | 1.57 (0/6) | 1.59 (0/6) | 1.30 (1/6) | 1.32 (0/6) | 1.19 (1/6) |
| libsodium | 60 | 2.00 (0/60) | 1.97 (0/60) | 1.70 (0/60) | 1.49 (0/60) | 1.46 (0/60) |
| All core programs | 97 | 1.77 (0/97) | 1.77 (0/97) | 1.56 (4/97) | 1.35 (6/97) | 1.33 (8/97) |

Wasmtime was the only one of the others that supports the Component Model.

Leaving out cryptography, the difference from the 3 that use LLVM is small. For the 14 applications it is around 1.1 times against WAMR and WAVM, and for some single programs the difference cannot be told apart from the noise.

The large differences in the public-key cryptography of libsodium, in `ed25519` and in `blind-sig` come from finding 128-bit multiplications and replacing them with a single instruction of the CPU. If the same code used wide arithmetic of Wasm, the difference would shrink in runtimes that support it.

<details><summary>Results for each program (ms, and the time taken by the others as a ratio)</summary>

| Benchmark | blood ms | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cm-online-stats | 9.95 | 1.43 | — | — | — | — |
| rust-template | 7.00 | 1.67 | — | — | — | — |
| rust-wasmprinter | 7.50 | 1.81 | — | — | — | — |
| rust-wat | 6.00 | 1.75 | — | — | — | — |
| wat-bytecode-interp | 4.42 | 1.46 | — | — | — | — |
| shootout-base64 | 2.92 | 1.12 | 1.15 | 0.99 | 0.90 | 0.98 |
| shootout-ctype | 4.55 | 1.16 | 1.21 | 1.05 | 1.12 | 0.95 |
| shootout-ed25519 | 1.48 | 3.70 | 3.63 | 2.72 | 2.58 | 2.62 |
| shootout-fib2 | 8.18 | 1.14 | 1.12 | 0.91 | 0.89 | 1.09 |
| shootout-gimli | 1.44 | 2.91 | 2.89 | 2.52 | 1.00 | 2.36 |
| shootout-heapsort | 13.52 | 1.13 | 1.17 | 1.02 | 1.02 | 0.99 |
| shootout-keccak | 3.81 | 3.68 | 2.78 | 1.00 | 1.03 | 1.01 |
| shootout-matrix | 5.63 | 1.73 | 1.73 | 1.05 | 1.85 | 1.00 |
| shootout-memmove | 209.71 | 1.10 | 1.08 | 1.37 | 1.04 | 1.02 |
| shootout-minicsv | 3.31 | 2.49 | 2.38 | 1.61 | 1.17 | 1.19 |
| shootout-random | 54.40 | 1.11 | 1.10 | 1.00 | 1.00 | 1.00 |
| shootout-ratelimit | 3.60 | 1.18 | 1.26 | 3.08 | 1.18 | 1.19 |
| shootout-seqhash | 4.36 | 1.11 | 1.08 | 1.07 | 1.12 | 1.04 |
| shootout-sieve | 3.56 | 1.90 | 2.05 | 1.01 | 1.29 | 1.02 |
| shootout-switch | 0.52 | 1.20 | 1.17 | 1.14 | 1.07 | 1.01 |
| shootout-xblabla20 | 3.71 | 1.14 | 1.14 | 1.27 | 1.09 | 1.07 |
| shootout-xchacha20 | 4.13 | 1.01 | 1.01 | 0.85 | 1.01 | 0.99 |
| blake3-scalar | 4.64 | 1.12 | 1.10 | 1.04 | 1.01 | 1.04 |
| bz2 | 7.30 | 1.04 | 1.11 | 1.02 | 1.06 | 0.98 |
| gcc-loops | 2.80 | 1.31 | 1.36 | 1.14 | 0.97 | 1.23 |
| hashset | 9.73 | 1.19 | 1.25 | 1.14 | 1.10 | 1.19 |
| quicksort | 15.62 | 1.05 | 1.46 | 1.01 | 1.00 | 1.00 |
| regex | 4.75 | 1.33 | 1.59 | 1.16 | 1.18 | 1.03 |
| richards | 6.96 | 1.67 | 1.57 | 4.09 | 1.14 | 1.32 |
| rust-compression | 12.07 | 1.28 | 1.35 | 1.21 | 1.04 | 1.20 |
| rust-html-rewriter | 6.90 | 1.69 | 1.63 | 2.52 | 1.30 | 1.17 |
| rust-json | 6.91 | 1.18 | 1.22 | 1.07 | 1.02 | 0.96 |
| rust-protobuf | 14.27 | 1.22 | 1.23 | 1.25 | 1.13 | 1.12 |
| sqlite3 | 19.83 | 1.52 | 1.86 | 1.69 | 1.13 | 1.14 |
| tinygo-json | 5.03 | 1.71 | 1.79 | 3.06 | 1.02 | 1.09 |
| tinygo-regex | 5.16 | 1.65 | 1.54 | 1.46 | 1.15 | 1.12 |
| blake3-simd | 3.89 | 1.45 | 1.44 | 0.98 | 1.00 | 1.00 |
| blind-sig | 2.56 | 5.83 | 5.63 | 2.32 | 2.54 | 2.31 |
| hex-simd | 8.60 | 1.04 | 1.06 | 1.07 | 1.00 | 1.05 |
| intgemm-simd | 5.13 | 1.14 | 1.23 | 1.38 | 1.73 | 1.00 |
| meshoptimizer | 5.12 | 1.12 | 1.16 | 1.08 | 1.07 | 1.04 |
| pulldown-cmark | 8.20 | 1.31 | 1.31 | 1.33 | 1.14 | 1.11 |

Some of libsodium.

| Benchmark | blood ms | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box_easy | 1.22 | 4.28 | 4.21 | 2.46 | 2.90 | 2.39 |
| scalarmult | 1.37 | 4.15 | 4.14 | 2.48 | 2.81 | 2.32 |
| sign | 209.41 | 3.78 | 3.72 | 2.28 | 2.42 | 2.24 |
| onetimeauth7 | 2.96 | 2.60 | 2.55 | 1.80 | 1.71 | 1.55 |
| aead_chacha20poly1305 | 2.58 | 2.09 | 2.20 | 2.70 | 1.50 | 1.48 |
| hash | 2.97 | 1.27 | 1.24 | 1.46 | 1.15 | 1.10 |
| pwhash_argon2id | 381.26 | 1.29 | 1.32 | 1.23 | 1.02 | 1.03 |
| stream2 | 41.09 | 1.08 | 1.09 | 1.10 | 1.06 | 1.07 |
| siphashx24 | 4.01 | 1.05 | 1.03 | 1.05 | 1.10 | 1.04 |

</details>

### Compared with native C

17 of the shootout programs were compiled directly with `-O3` of the same Clang, and compared with the faster of the builds with and without `-march=native`. The Blood version took 1.06 times as long in the geometric mean. It is slower in `ed25519` (1.74 times), `ctype` (1.62), `matrix` (1.40) and `seqhash` (1.23), and faster in `gimli` (0.57 times) and `minicsv` (0.79). The difference that remains in `ed25519` is because the results of the products go through Wasm memory.

## The first run

Time from being given a new `.wasm` until the program ends (ms). Minimum of 5 runs (3 for Winch). "Before" is the version that built the first run with `-O0` of Clang as well. Wasmtime compiles on 4 cores and does not use its cache. Winch is a compiler in Wasmtime that is made to translate quickly.

| Program | Before | blood | Wasmtime | Wasmtime (Winch) |
| --- | ---: | ---: | ---: | ---: |
| shootout-switch | 186 | 8 | 33 | 19 |
| shootout-fib2 | 192 | 13 | 39 | 27 |
| shootout-random | 266 | 93 | 87 | 102 |
| rust-json | 269 | 21 | 89 | 51 |
| rust-protobuf | 242 | 32 | 78 | 62 |
| regex | 583 | 26 | 212 | 76 |
| tinygo-json | 671 | 28 | 272 | 60 |
| sqlite3 | 1,126 | 61 | 428 | 199 |
| blake3-simd | 676 | 20 | 41 | 33 |
| **Total of 37** | 14,034 | 1,114 | 3,733 | 2,050 |

It is faster than Cranelift in 36 of the 37 programs, and faster than Winch in all 37. `shootout-random`, where it lost to Cranelift, computes for a long time, so the speed of the resulting code matters more than the speed of translating. Even the smallest program takes about 8 ms.

For components it is faster than Wasmtime in all 5. Minimum of 10 runs. "Before" is the version that wrote only the functions for passing values in C and ran Clang once on the first run.

| Components | Before | blood | Wasmtime |
| --- | ---: | ---: | ---: |
| cm-online-stats | 117 | 16 | 37 |
| rust-template | 154 | 36 | 275 |
| rust-wasmprinter | 147 | 30 | 187 |
| rust-wat | 137 | 28 | 228 |
| wat-bytecode-interp | 63 | 12 | 21 |
| **Total of 5** | 617 | 122 | 748 |

These tables do not include the time to build the base. When there is no base, that is, once right after installing or after updating Clang or the translator, it takes 0.7–0.9 seconds for core programs and 1.1–1.3 seconds for components.

### Speed of the first-run code

Ratio of the time taken, comparing only the measured part (geometric mean). Minimum of 7 runs each, in turns.

| Group | Ratio to the optimised version | Largest | Ratio to Wasmtime |
| --- | ---: | ---: | ---: |
| shootout | 1.35 | 3.83 | 0.88 |
| Applications | 1.17 | 1.47 | 0.89 |
| SIMD | 1.42 | 3.18 | 0.97 |
| Components | 1.36 | 1.60 | 0.84 |

This translation has no optimising stage, yet the code runs about as fast as code optimised by Cranelift. The largest difference is in `ed25519`, where only the optimised version replaces 128-bit multiplications.

From the second run on, the optimised version is used. The time outside the measured part is 1.3 ms for the Blood version, 5.3 ms for Wasmtime, 6.0 ms for WasmEdge, 7.1 ms for Wasmer, 11.3 ms for WAMR and 44.6 ms for WAVM (minimum for the same precompiled program).

## Compile time

Total seconds to build the optimised versions. The programs were compiled one at a time. The Blood version uses 4 cores within one program.

| Group | blood | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Components | 26.4 | 0.6 | — | — | — | — |
| shootout | 16.2 | 0.5 | 0.7 | 19.8 | 22.2 | 17.6 |
| Applications | 50.3 | 1.8 | 2.0 | 143.5 | 176.3 | 146.4 |
| SIMD | 8.7 | 0.4 | 0.4 | 19.5 | 24.1 | 20.7 |
| libsodium | 58.4 | 2.4 | 2.7 | 99.8 | 117.2 | 101.1 |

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
