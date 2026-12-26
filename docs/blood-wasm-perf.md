# What makes the Wasm runtime fast

[`wasm`](../pkgs/wasm) runs WebAssembly modules and components. Its translator is written in Blood. This page sums up how fast it is and which ideas made it so. The details are elsewhere: [all measurements](../bench/WASM.md), [how it works](../pkgs/wasm/README.md#how-it-works) and [what to do next](../pkgs/wasm/TODO.md).

**In short.** On x86-64 Linux, 97 programs run 1.80 times as fast as with Wasmtime and 1.35 times as fast as with WAVM, the closest of the five runtimes compared. A new `.wasm` finishes its first run in about a quarter of the time Wasmtime takes. The price is the optimised version, which takes seconds to build, in the background. Five ideas matter most:

- **Translate twice.** The first run uses machine code made in one pass, in milliseconds. Later runs use code from Clang.
- **Let the first run teach the second.** It counts branches, and Clang gets those counts and only the functions that were busy.
- **Leave work to the hardware and the kernel.** The MMU checks the bounds of memory, and pages that were never touched are not cleared.
- **Do once what does not depend on the input.** The WASI host is compiled once, so a first run starts neither Clang nor a linker.
- **Turn what Wasm cannot express back into one instruction.** Products of 128 bits are the main case.

Contents: [results](#results), [both versions](#ideas-in-both-versions), [starting](#starting-quickly), [the first translation](#fast-code-from-one-pass), [recording](#recording-the-first-run), [the optimised version](#the-optimised-version), [building it](#building-it-sooner), [what did not work](#what-did-not-work), [measuring](#how-it-was-measured), [limits](#where-it-is-slow)

## Results

All numbers are from one virtual machine with 4 cores of an Intel Xeon (Emerald Rapids, 2.10 GHz), in December 2026. The compile times and the async calls come from an earlier machine with Sapphire Rapids. AArch64 and macOS pass the tests, but their speed was never measured.

**Run time.** How many times as long the others take, as a geometric mean. In parentheses is the number of programs in which the other was faster by more than 0.5%. Compiling and starting are not included. The other runtimes compiled in advance too.

| Group | Programs | Wasmtime | Wasmer | WasmEdge | WAMR | WAVM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| shootout | 17 | 1.59 (0) | 1.57 (0) | 1.33 (1) | 1.20 (3) | 1.20 (4) |
| Applications | 14 | 1.50 (0) | 1.55 (0) | 1.66 (1) | 1.24 (1) | 1.27 (2) |
| SIMD | 6 | 1.49 (1) | 1.51 (1) | 1.23 (1) | 1.27 (1) | 1.13 (1) |
| libsodium | 60 | 1.98 (0) | 1.95 (0) | 1.67 (1) | 1.47 (5) | 1.44 (0) |
| **All core programs** | 97 | 1.80 (1) | 1.79 (1) | 1.57 (4) | 1.37 (10) | 1.35 (7) |
| Components | 5 | 1.69 (0) | — | — | — | — |

These are the versions made without a record of a first run. With one, the applications take another 6% less. Compared with the same C compiled directly to native code, 17 small programs take 1.01 times as long.

**First run.** Total time from a new `.wasm` to the end of the program (ms). Winch is the compiler of Wasmtime that is made to translate quickly.

| | blood | Wasmtime | Wasmtime (Winch) |
| --- | ---: | ---: | ---: |
| 37 core programs | 848 | 3,288 | 1,747 |
| 5 components | 89 | 618 | — |
| `sqlite3` | 43 | 391 | 168 |
| `spidermonkey-json`, 6.9 MB | 106 | 2,307 | 574 |

It is the fastest in each of these programs. `hex-simd` writes 63 MB, and passing that to the measuring script takes 50–70 ms with every runtime. So the first row makes the runtimes look a little closer than they are.

**Translation alone.** Time to turn a `.wasm` into a file with machine code (ms, minimum of 9 runs, or of 4 for Wasmtime). For the Blood version this is `compile` with `BLOOD_WASM_TIER=quick`, which makes a standalone executable.

| Program | `.wasm` | blood, 1 core | blood, 4 cores | Winch, 4 cores | Cranelift, 4 cores |
| --- | ---: | ---: | ---: | ---: | ---: |
| `sqlite3` | 0.9 MB | 41 | 25 | 115 | 364 |
| `spidermonkey-json` | 6.9 MB | 237 | 82 | 558 | 2,397 |
| `starlingmonkey-json` | 11.4 MB | 317 | 117 | 842 | 3,217 |
| `tract-onnx-image-classification` | 25.8 MB | 366 | 141 | 1,027 | 3,923 |

**Building the optimised version.** This is what is slow. 42 programs take 91.5 seconds without a record and 40.6 with one. Wasmtime needs about 3.

**Async calls between two components.** A call that returns on the spot takes 13 ns, and 2,071 ns in Wasmtime.

## How it is put together

```text
.wasm ─ parse and validate ─ assemble if a component ─┬─ machine code ─ combine with the base ─ first run
                                                      │                                            │ how often each branch was taken
                                                      └─ C ─ clang -O3 ◀───────────────────────────┘
                                                                 └─ executable for later runs
```

The two translations share the parsing and the layout of the whole program. Each validates the function bodies as it reads them. Both make position-dependent code at fixed addresses on x86-64 Linux. That is what lets them be [mixed in one executable](#building-it-sooner) later.

The effects below were each measured against the version just before the change, some of them on the earlier machine. They cannot be multiplied with each other.

## Ideas in both versions

**No instructions for bounds checks.** Each memory gets 8 GiB of address space, and only the valid part can be accessed. A 32-bit address plus a 32-bit offset never leaves that space, so the MMU catches every access out of range. The space starts at a constant address, so on x86-64 no register has to hold it.

**One instruction for 128-bit products.** Wasm 2.0 cannot give the upper half of a 64-bit product, so compilers call a function named `__multi3`, which does it in many steps. The translator finds this function and uses the multiply instruction of the CPU instead. It goes neither by the name nor by the sequence of instructions. [It computes with polynomials](../pkgs/wasm/wasm_wide.blood) to prove that the result is the product modulo 2^128. This is why public-key cryptography shows the largest lead: `shootout-ed25519` takes 3.75 times as long in Wasmtime, and 2.6–2.7 times in the runtimes that use LLVM as well.

**Short copies in place.** In 6 programs that copy often, 77–99% of the copies whose length is not constant move at most 32 bytes. These became a few loads and stores instead of a call to `memmove`.

**No clearing of pages that are already zero.** Many programs grow their memory and then clear it, although the kernel hands out zeroed pages. A `memory.fill` with 0 of 1 MiB or more first asks the kernel which pages were ever touched, and skips the rest. With this and the short copies, `rust-compression` takes 0.40 times as long as before, `shootout-memmove` 0.89 and `tinygo-json` 0.90.

**Components without a layer in between.** Which instance calls which function is settled at translation time. [Each call across a boundary](../pkgs/wasm/wasm_adapter.blood) gets a function of its own, written in Wasm instructions, that copies data straight from one memory to the other. The same two translators handle it like guest code, and Clang can inline it until the call disappears.

**Async that costs nothing if nothing waits.** A component that imports no function that can wait cannot stop halfway. Its functions run on the stack of the caller, even if they are `async`. Such a call went from 86 to 13 ns.

## Starting quickly

A first run was built with `clang -O0` at the beginning. The 37 core programs then took 14 seconds in total, not 0.85.

**A base that is built once.** WASI and the rest of the environment do not depend on the program. They are compiled once into [an executable with empty sections](../pkgs/wasm/wasm_first.blood) at fixed addresses. A first run only writes the machine code to a file, and the base maps it into the empty places. Mapping the code instead of copying it, together with fewer steps to translate, took 21% off the time before the program starts.

**Translating on all cores, but only when it pays.** Functions are translated in batches at the same time. Below 64 KiB of code there is just one batch, because waking the other cores takes longer than the work. How functions are grouped depends only on the input, so the output is the same on every machine.

**Finding a known program without reading it.** The cache is looked up by a hash of the contents. The result is remembered by file number, size and times, so a later start does not read the input again. A start of `regex` went from 2.9 to 2.2 ms. The result is trusted only when the file had been unchanged for 3 seconds.

**A small libc.** A statically linked glibc executes `cpuid` about 90 times when it starts. In a virtual machine each one leaves for the hypervisor, which adds up to 0.5 ms. The runtime needs little of a libc, so [it brings its own](../pkgs/wasm/wasm_libc.blood). Time outside the measured part of a program went from 1.1 to 0.6 ms. Wasmtime needs 5.2 ms and WAVM 44.

## Fast code from one pass

The first translation reads each function once and writes instructions at once, with no optimising stage. Its code still takes only about 0.8 times as long as code from Cranelift, and 1.19 times as long as the optimised version in applications.

**Values become instructions late.** The translator keeps track of the Wasm stack as registers, constants and local variables. An instruction appears only when a value is used. A comparison and the branch after it become one instruction, and so do an address and the constant added to it.

**Validation collects what the translator needs.** Every function has to be validated anyway. [The same pass](../pkgs/wasm/wasm_check.blood) counts how often each local is used and writes down its reads and writes. One walk backwards over that list, or two if there are loops, [finds every last read](../pkgs/wasm/wasm_live.blood). A dead value is not saved around a call, and its register can be overwritten.

**Registers go where the loops are.** Often used locals live in registers. A loop that makes no calls can also use the registers a call would destroy, so the locals it reads most move there while it runs. The measured part of `blind-sig` went from 7.6 to 4.6 ms.

**Writes to the frame wait.** A new value of a local in the frame stays in a spare register until that register is needed or a branch comes. If the value is replaced before that, it is never written.

**Slow instructions are avoided.** Dividing by a constant becomes a multiplication: `shootout-random` went from 88 to 57 ms. Two shifts that rotate the lanes of a vector become a rotation. Together with last reads, late writes and aligned loops, this took 29% off `blake3-simd` and 3.5% off the mean of 42 programs.

## Recording the first run

**Counting in short bursts.** Counting every branch all the time made first runs up to 1.8 times slower. So [counting is on for 0.2 ms at a time](../pkgs/wasm/wasm_blob.blood), with pauses that start at 1 ms and triple each time. During a pause, the busy branches are rewritten to jump past their counters, so they run at full speed. Rarely passed places keep counting. Recording now makes a first run about 5% longer.

**Counting less than everything.** One way out of each branch and each function entry is enough. All other counts follow by adding and subtracting.

**A format without a runtime library.** The counts reach Clang as a sample profile, which is a text file. The effect on the optimised version, compared with no record:

| Group | Mean | Best | Worst |
| --- | ---: | ---: | ---: |
| Applications | 0.94 | 0.80 | 1.02 |
| Components | 0.91 | 0.81 | 1.01 |
| SIMD | 0.99 | 0.97 | 1.02 |
| shootout | 1.01 | 0.94 | 1.16 |

Each program was recorded and measured with the same input, so this is the best case.

**Clang needs holding back.** With a profile it unrolls short loops, and copies their first turns out in front of them. Both are limited to the cases that pay: unrolling needs 20 turns on average, and copying at most 2. When the step of a loop is a variable, unrolling needs a division to find the number of turns, which made the sieve 1.7 times slower. Clang has no option against that, so for such loops the profile says 18 turns when it was 18 to 127.

## The optimised version

Most of the work is done by Clang at `-O3`. What helped was removing what gets in its way.

**Wide vectors, but only for a clear gain.** Clang may pack straight-line code into registers of up to 512 bits. `shootout-xchacha20` and `shootout-ctype` take about 0.8 times as long. Without the condition of a clear gain, `gimli` took 2.9 times as long, because most of the work became shuffling.

**Code at aligned addresses.** A short loop that crosses a 64-byte boundary can take more than twice as long, and a branch across 32 bytes is slow too. `shootout-fib2` changed by 15% when only the functions in front of it changed. Loops now start at multiples of 64 bytes and functions at multiples of 32, so the speed no longer depends on what happens to come before.

## Building it sooner

Building 42 programs with a record went from 124 seconds to 66 in one round of changes, and from 58.0 to 40.6 in a later one. The two were measured separately.

**Only busy functions go to Clang.** The functions that make up 99.5% of the run are compiled. All others keep the machine code of the first translation, [linked into the same executable](../pkgs/wasm/wasm_mix.blood) at the addresses it already has. The two kinds of code call each other directly in most cases. In SpiderMonkey, 380 of 14,000 functions go to Clang, and the build takes 5.9 seconds instead of 32.6. The run time did not change in the mean of 41 programs (1.005). The risk is a later input that spends its time elsewhere: programs made only of first-run code take 1.26 times as long on average, and 2.5 times in the worst case.

**Splitting the C.** Parts of about equal size are compiled on all cores. Short functions are visible in every part, so they can still be inlined. A very large function gets a part of its own, because its time grows faster than its size when others are inlined into it.

**Turning off what costs time and gives nothing.** Loops with a fixed count are unrolled completely only up to 8 times. In nested loops, this step had made one function of `rust-wat` take more than 10 seconds. A pass that considers moving values into the mask registers of AVX-512 took up to half of the time in large functions. It is off.

**Compiling the host once.** With a record, the C of the WASI host is a finished object for core modules. A small program is built in 0.1 seconds, where it took 0.3. Components do not have this yet.

## What did not work

- **Light compilation for rare functions.** `-O1` without inlining still took four fifths of the CPU time in large programs. Keeping the first-run code replaced it.
- **Turning unrolling off** when there is a record. It avoided the slow divisions, but made `blind-sig` slower than without a record.
- **Compiling the small libc into every program.** Builds without a record took 0.25 seconds longer. It is now an object of its own.
- **`memmove` with 32-byte registers** instead of 64. It was 1–3 ns slower for 65–256 bytes.
- **More segments in the executable.** Each is one more memory area for the kernel. With too many, growing a memory by one page went from about 500 to about 1,900 ns.

## How it was measured

Most of these gains are a few per cent. On a shared virtual machine that is less than the noise, so the tool mattered as much as the ideas.

- **Clock cycles instead of time.** The clock moved between 2.9 and 3.8 GHz. Before and after each run, a chain of multiplications shows how fast it is: each waits for the one before, so the number of cycles is known.
- **The probe can be wrong as well.** An earlier one was a short loop. It ran at half speed whenever it crossed a cache line, and all numbers had to be measured again.
- **Disturbed runs are dropped.** Another virtual machine on the same core can halve the speed. A second loop notices that.
- **Versions take turns,** and the median counts. Repeated this way, results agreed within about 0.5%. Taking the minimum time moved by up to 20%.

This tool is not in the repository yet. `just wasm-rt-bench` takes the minimum time.

**Fast and wrong does not count.** The [specification tests](../pkgs/wasm/README.md#tests) pass in every mode, with 59,070 assertions each. In the mode that mixes both kinds of code it is 58,994, because two files do not fit it. Random programs are compared between the two translations. The output of the benchmark programs was compared with Wasmtime. Deliberate mistakes were put into the code to see whether the tests notice, and where they did not, the tests were improved.

The cache holds machine code, so its safety is part of the design. `run` refuses to show a program the directory that contains the cache. Code pages are writable only while counters are being rewritten, and not executable during that time.

## Where it is slow

- **Building.** Seconds per program, up to 112 without a record for the largest one tried. With a record the largest function decides, as it cannot be split.
- **`hex-simd`.** Its measured part takes 1.6–1.7 times as long as with the others, because the pages that were not cleared are prepared there now. From start to end it is still the fastest, with 38 ms against 54 for the next.
- **A few small programs with a record.** `shootout-ed25519` takes 16% longer than without one, `shootout-fib2` 14% and `shootout-minicsv` 8%. The cause is not known.
- **`shootout-base64` and parts of libsodium.** WAMR takes 0.88 and 0.94 times as long.
- **Many values at once in the first run.** `shootout-gimli` uses more than 25, and takes 2.5 times as long as the optimised version.
- **Other platforms.** Recording, mixing and the small libc exist only on x86-64 Linux.

[The list of what to do next](../pkgs/wasm/TODO.md) has these with what could be done about them.
