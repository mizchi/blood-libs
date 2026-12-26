# Wasm runtime

An ahead-of-time (AOT) runtime that runs WebAssembly modules and components. The translator is written in Blood. The first run goes straight to machine code without going through C, so the program starts at once. Later runs use an executable that was turned into C and optimised by Clang. For WASI, it supports preview1, 0.3, and the part of 0.2 that 0.3 components actually use. It is not a port of another runtime.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@wasm-v0.1.0 --path pkgs/wasm --caps Env,Fs,Process,Scheduler,Stdio --allow-ffi
```

It starts Clang and the translated program, hence the long list. A project can have the command line below as its own program. It needs `ffi: Ffi {}` in its `package.blood` too.

```blood
pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio, std.sys.Fs, std.sys.Process, std.sys.ProcSys, std.os.Libc } {
    provide { std.tasks.PoolTasks } { wasm.cli.start(std.os.args()) }
}
```

```sh
just wasm-rt run app.wasm one two                 # run with arguments
just wasm-rt run --dir . --env LANG app.wasm      # show it the current directory and the environment variable LANG
just wasm-rt run --dir data::/ --env MODE=fast app.wasm
just wasm-rt compile app.wasm app                 # make a standalone executable
just wasm-rt compile app.wasm app app.counts      # the same, tuned to a recorded run (see "Settings")
just wasm-rt emit app.wasm > app.c                # look at the generated C

wasm-tools parse examples/shout.wat -o shout.wasm # an example with 2 components
just wasm-rt run shout.wasm                       # HELLO, COMPONENT MODEL!
```

Running needs Clang (confirmed with 18). Whether the input is a module or a component is told from its contents.

When `run` sees an input for the first time, it translates it straight to machine code, runs it at once, and builds the optimised version in the background. On x86-64 the first run also records which branches were taken, and the optimised version is built around what it saw. From then on it uses the optimised version and only has to start it. A program whose first run takes long also runs to the end in the first-run version, so set `BLOOD_WASM_TIER=best` if you want full speed from the start. Both versions are kept in `~/.cache/blood-wasm` and are reused as long as the input, Clang and the settings are the same. What decides this is a hash of the contents of the input, which is computed in pieces on all cores if the input is large. To avoid reading a large input every time, the result is also remembered by the file number, size and times of the input, and these are trusted once 3 seconds have passed since its last change.

The cache holds machine code, so a program that can write there could change its own code or that of another program and leave the sandbox. `run` therefore refuses a `--dir` that is the cache or contains it, also through a symbolic link: `/` always, and `~` unless `BLOOD_WASM_CACHE` moves the cache out of it. The directory is compared with the cache and the directories above it, so it is not noticed if the cache is mounted a second time inside it.

Translating straight to machine code is used in the environments below. Elsewhere the first run is also built with Clang (`-O0`), which took 0.2–1.1 seconds on the machine used for the measurements.

| CPU | OS | How it was checked |
| --- | --- | --- |
| x86-64 (`x86-64-v3` or later, with AVX2 and BMI2) | Linux | All tests on real hardware |
| AArch64 (with dot product instructions, which every Apple silicon model has) | Linux | All tests under QEMU emulation |
| AArch64 | macOS | The tests listed below on Apple silicon in GitHub Actions. No speed was measured |

[The measurements](../../bench/WASM.md) compare it with Wasmtime, Wasmer, WasmEdge, WAMR and WAVM.

## What is supported

| Kind | Supported | Not supported |
| --- | --- | --- |
| Core | Wasm 2.0 (SIMD, bulk memory operations, reference types, multi-value), tail calls, multiple memories, extended constant expressions, relaxed SIMD, wide arithmetic | GC, exceptions, threads, memory64, typed function references, custom page sizes |
| Component Model | Passing value types, resources, nesting and aliases, several string encodings, post-return, `async`, `stream` and `future` (including transfer, cancellation and backpressure) | Cooperative threads (`thread.*`), `error-context`, `map`, importing and exporting values and `start`, anything that uses GC types |
| WASI 0.3 | `cli`, `clocks`, `random`, `filesystem` | `sockets`, `http`, `clocks/timezone` |
| WASI preview1 | All 72 official tests | Creating sockets (not in the original specification either) |
| WASI 0.2 | `cli`, `clocks`, `random`, `filesystem`, `io` | `sockets`, `http`. There are no plans to extend it |

When you build a WASI 0.3 component in Rust, the standard library also imports 0.2 interfaces. The 0.2 layer is kept for that.

For components, types are checked only as far as linking and translating need. It may accept a component that is not valid under the specification, so pass input you do not trust through `wasm-tools validate` first. Core modules are validated as the specification says.

## How it works

```text
.wasm ─ parse and validate ─ assemble if a component ─┬─ machine code ─ combine with the base ─ first run
                                                      │                                            │ how often each branch was taken
                                                      └─ C ─ clang -O3 ◀───────────────────────────┘
                                                                 └─ executable for later runs
```

**Memory.** Each linear memory gets 8 GiB of address space, and only the valid part of it can be read and written. The sum of a 32-bit address and a 32-bit offset always falls inside this, so the MMU catches references out of range and no instructions are needed to check bounds. The start address is a constant, so no register has to hold the base of the memory. The exception is the first-run machine code on AArch64: a 64-bit constant cannot be written in one instruction there, so the start address stays in a register.

In 6 programs that copy often, 77–99% of the calls to `memory.copy` with a length that is not constant move at most 32 bytes, and more than half move less than 8. Such a copy is [done in place](wasm_runtime.blood) with a few loads and stores instead of calling `memmove`. In contrast, many programs clear a large block right after `memory.grow`, although the kernel hands out pages that are already zero. So a `memory.fill` with 0 of 1 MiB or more first asks the kernel (`/proc/self/pagemap`, only on Linux) which pages were ever touched, and skips the others.

**The first translation.** Machine code is written directly [while reading the function body once from the start](wasm_fast.blood). A value on the stack is remembered as a register, a constant or a local variable, and becomes an instruction only when it is used. Local variables that are used often are counted beforehand, when the function is validated in one pass, and stay in registers. While a loop that makes no calls runs, the variables it reads most that had no register move from the frame to registers that a call would destroy; writes also go to the frame, so no way out of the loop needs extra code. Reads are passed on to at most 16 surrounding loops, so that deep nesting does not make translation slow.

Validation also writes down every read and write of a local variable, and [going through them once backwards](wasm_live.blood) (twice in a function with loops) finds where each value is read for the last time. A value that is not read again is not saved around a call, and the last instruction to read it may overwrite its register. A value written to a variable that lives in the frame stays in a spare register as well, and is written to the frame only when that register is needed or before a branch. A value that is replaced before then is never written.

A branch right after a comparison, and adding a constant to an address, are merged into a single instruction. Two shifts that together rotate the 32-bit or 64-bit lanes of a vector become a rotation. On x86-64 it is one instruction and needs a rotation by whole bytes, or AVX-512, which is used if this machine has it and `BLOOD_WASM_CPU` is `native`. On AArch64 it is two instructions. Also on x86-64, the heads of loops are aligned to 32 bytes, and dividing by a constant becomes a multiplication by its reciprocal, for quotients and remainders, signed and unsigned, 32-bit and 64-bit (on AArch64, where dividing is faster, only for unsigned 32-bit quotients). Functions are gathered into batches that are translated on all cores at once; how they are gathered depends only on the input, so the result does not depend on the number of cores. A program with less than 64 KiB of code is a single batch, because waking the other cores takes longer than translating it. Everything up to register allocation is shared between x86-64 and AArch64, and only [what comes after choosing instructions](wasm_target.blood) is written for each CPU.

**The base.** The environment a program runs in, such as WASI, does not depend on the input, so it is built with Clang only once, as [an executable with empty sections at fixed addresses](wasm_first.blood). From the second program on, neither Clang nor a linker runs. `run` writes the machine code to a file of its own, and the base maps that file to the fixed addresses when it starts, so the base itself is never copied. `compile` has to make a single executable, so with `BLOOD_WASM_TIER=quick` or `count` it adds the machine code to a copy of the base and rewrites the ELF header. The base for components holds, besides WASI, the functions that deal with tables of handles and with waiting.

On x86-64 Linux neither the base nor the optimised executable contains glibc. When a statically linked glibc starts, it executes `cpuid` about 90 times to learn the sizes of the caches. In a virtual machine each of these leaves for the hypervisor, which added up to 0.5 ms here, more than a third of the time a short program took to start. The runtime needs only system calls, a clock, memory allocation and a few functions on bytes and strings, so [it brings its own](wasm_libc.blood). This is compiled once, kept in the cache and linked into every executable. The optimised executable still uses glibc when `BLOOD_WASM_CPU` is not `native`, as an older CPU also needs the mathematical functions, when `BLOOD_WASM_CFLAGS` is set, and when the cache cannot be written.

On AArch64 the base also takes the machine code from a separate file, but reads it into memory. `compile` leaves the base as it is and puts that file after it, because on macOS a signed executable no longer starts once its contents have been changed. Low addresses cannot be used there either. The address of the code is not known until it runs, so inside the code only relative branches are used, and the start address is added to values that point to functions when they are loaded.

**The optimising compilation.** The C is split into parts of about equal size, which are compiled at the same time on all cores. Short functions are made visible to every part, so that they can be inlined across the split. Loops with a fixed count are unrolled completely only up to 8 times, because repeating this in nested loops made one function of `rust-wat` take more than 10 seconds. On x86-64 the heads of loops are aligned to 64 bytes: a short loop that crosses such a boundary can take more than twice as long, and whether it did was a matter of luck before. Clang may pack straight-line code into SIMD registers of up to 512 bits there, but only when its estimate shows a clear gain. Without that condition anything wider than 128 bits made `gimli` 2.9 times slower, because most of the work became shuffling. AArch64 stays at 128 bits.

**Recording the first run.** Knowing which way branches go lets Clang keep the common path straight, inline what is called often and leave alone what is not. The first-run code on x86-64 counts this for itself, for one way out of each branch and for each function entry; [the counts of all other places follow by adding and subtracting](wasm_code.blood). They reach Clang as a sample profile, which is a text file and needs none of its runtime libraries.

Two of the things Clang does with a profile had to be held back. It unrolls loops by the number of turns the profile shows, which does not pay for short ones, so loops that turn less than 20 times on average are left alone. It also copies the first turns of a loop that rarely repeats out in front of it, which is now done only for loops that turn at most twice on average. One case needed more: when the step of a loop is a variable, as in the sieve of Eratosthenes, finding the number of turns takes a division, and unrolling made such a loop 1.7 times slower at 34 turns. Clang does this only when it has a profile, and has no option to turn it off. So for a loop of this kind that turns 18 to 127 times on average, [the profile shows 18 turns](wasm_code.blood). Longer loops earn the division back.

Counting everything all the time made the first run up to 1.8 times slower. So [counting is on for only 0.2 ms at a time](wasm_blob.blood), with pauses in between that start at 1 ms and triple each time. Only the places that are passed often are paused. The rest keep counting, and their counts are scaled by the share of time the others were on. The counting instruction for a branch is kept out of line; pausing it means rewriting the branch to jump straight to its target, so the code then runs at its original speed. Only a function entry and a target of `br_table` keep an instruction that does nothing.

With a record, only the functions that make up 99.5% of the run go to Clang, together with the counts. The busiest of them are gathered into one part, where they can be inlined into each other. A very large function gets [a part of its own](wasm_program.blood): it can take several seconds alone, and longer still when other functions are inlined into it. On x86-64 the heads of functions are aligned to 32 bytes, because a branch across such a boundary is slow. Without this, the same instructions ran 15% slower in `shootout-fib2` when the functions in front of them changed. A record holds a hash of the input it was made from, and is ignored for any other input. The background work starts when the first run ends, or after 1 second.

**Mixing in first-run code.** All other functions [keep the machine code of the first translation](wasm_mix.blood). In a large program nearly every function is of this kind: of the 14,000 in SpiderMonkey, 380 go to Clang. Compiling the others took four fifths of the CPU time even when it was done lightly, and the first translation is more than 100 times faster. Its code goes to the same fixed addresses as in a first run, and so does the state it works on. Sizes of memories, globals and tables exist only there, and the C sees them as external variables at known addresses. The two kinds of code call each other directly in most cases, because the first translation keeps close to the calling convention of C. It relies on the upper half of a register that holds an `i32` being 0, so the C passes such arguments as 64-bit values. Only a function with arguments on the stack or with more than one result goes through a small wrapper. For core modules the C of the WASI host no longer depends on the input either, so it is compiled once, kept next to the bases and linked in.

This is done on x86-64 Linux when `BLOOD_WASM_CPU` is `native`, for programs whose tables never change and which have no tail calls and no references that could pass between the two. In all other cases the rare functions are compiled lightly (`-O1` without inlining), except with `BLOOD_WASM_CHUNK=0`, where all of the C is one part and gets the full optimisation. If a later input spends its time in functions that the record calls rare, it gets the speed of the first translation there. Whole programs built that way took 1.26 times as long on average, and 2.5 times in the worst of 41. With light compilation this was 1.19 and 2.1 times.

**128-bit multiplication.** Wasm has no instruction that gives the upper 64 bits of a product, so C and Rust compilers call a function named `__multi3`. The translator [finds this function](wasm_wide.blood) and replaces it with a form that uses a single multiply instruction of the CPU. It does not rely on the name or on the sequence of instructions: it computes with polynomials to confirm that the value written is equal to the product modulo 2^128. If that cannot be confirmed, the function is translated as it is. A call to such a function becomes the multiplication itself, in both translations. When the upper words of both operands are the constant 0, which is what multiplying two 64-bit values comes to, the first translation leaves out the cross products.

**Components.** Assembling them involves no conditional branches, so which instance calls which function is decided at translation time. [The linker](wasm_component.blood) evaluates the definitions in order to settle the layout, and makes [a function of its own](wasm_adapter.blood) for each call that crosses a boundary. Data is copied straight from the memory of the sender to that of the receiver, with no host representation in between. These functions are written in Wasm instructions and [gathered into one module](wasm_glue.blood) that is added to the program, so the same translator as for guest code can turn them into both the first-run machine code and the C to be optimised. In the optimised version, Clang inlines calls that pass only numbers, and the call itself can disappear.

**Async.** To wait in the middle of a function, a built-in function such as `waitable-set.wait` or a `stream.read` that waits synchronously is needed. The functions of a component that imports none of these always return, so even if they are `async` they run directly on the stack of the caller. Functions that can wait on the way are started on [a stack of their own](wasm_async.blood). In both cases, if the callee finishes without waiting, the result is returned on the spot and nothing has to be arranged for waiting. Functions in the callback form give back their stack while they wait. A stream copies the data once, from the memory of the writer to that of the reader, as soon as both ends are ready.

**Streams in WASI 0.3.** Files and standard input and output are read and written by the OS directly in the area the guest prepared. A 64 KiB buffer is used only when host ends are joined, such as when the standard input stream is passed on as standard output. What waits is reading and timers. While writing or a file operation is going on, the other tasks stop until it is finished.

| Files | What they do |
| --- | --- |
| [`wasm_reader`](wasm_reader.blood), [`wasm_module`](wasm_module.blood), [`wasm_layout`](wasm_layout.blood) | Parsing the binary, and numbering things across the whole program |
| [`wasm_code`](wasm_code.blood), [`wasm_simd`](wasm_simd.blood), [`wasm_wide`](wasm_wide.blood) | Validating function bodies and turning them into C, and finding 128-bit products |
| [`wasm_program`](wasm_program.blood), [`wasm_runtime`](wasm_runtime.blood), [`wasm_libc`](wasm_libc.blood) | Putting the whole C program together, the parts used at run time, and the small libc |
| [`wasm_check`](wasm_check.blood), [`wasm_live`](wasm_live.blood), [`wasm_fast`](wasm_fast.blood), [`wasm_target`](wasm_target.blood) | The first translation: validating function bodies and counting, finding last reads, register allocation, switching between CPUs |
| [`wasm_x64`](wasm_x64.blood), [`wasm_x64_ops`](wasm_x64_ops.blood), [`wasm_x64_simd`](wasm_x64_simd.blood) | Choosing and encoding instructions for x86-64 |
| [`wasm_a64`](wasm_a64.blood), [`wasm_a64_ops`](wasm_a64_ops.blood), [`wasm_a64_simd`](wasm_a64_simd.blood) | Choosing and encoding instructions for AArch64 |
| [`wasm_blob`](wasm_blob.blood), [`wasm_first`](wasm_first.blood), [`wasm_elf`](wasm_elf.blood) | Assigning addresses, the base, and putting the executable together |
| [`wasm_mix`](wasm_mix.blood) | Combining the machine code with the C of the functions that a record calls busy |
| [`wasm_component`](wasm_component.blood), [`wasm_adapter`](wasm_adapter.blood), [`wasm_glue`](wasm_glue.blood), [`wasm_async`](wasm_async.blood) | Linking components, passing values, async |
| [`wasm_wasi`](wasm_wasi.blood), [`wasm_host`](wasm_host.blood), [`wasm_wasi2`](wasm_wasi2.blood), [`wasm_wasi3`](wasm_wasi3.blood) | The WASI host |
| [`wasm_engine`](wasm_engine.blood), [`wasm_cli`](wasm_cli.blood) | Running Clang, and the commands |

## Settings

| Environment variable | Default | Meaning |
| --- | --- | --- |
| `BLOOD_CC` | `clang` | The Clang to use |
| `BLOOD_WASM_CPU` | `native` | The value of `-march` (`-mcpu` on AArch64). For an executable to run on another machine, give `x86-64-v3` or the like |
| `BLOOD_WASM_TIER` | None | With `best`, the first run also waits until optimising is done, without a record. With `quick`, no optimised version is made, and `compile` produces the first-run version too. With `count`, `compile` produces a first-run version that records (x86-64 only) |
| `BLOOD_WASM_OPT` | `3` | Optimisation level. `1` compiles faster |
| `BLOOD_WASM_STRICT` | None | If set, loads whose result is unused are always carried out |
| `BLOOD_WASM_CHUNK` | `80000` | Size of the parts compiled in parallel (in bytes of generated C). With `0` it is not split |
| `BLOOD_WASM_CFLAGS` | None | Extra options for the optimising Clang. Not used for the first-run base and the prepared WASI host |
| `BLOOD_WASM_CACHE` | `~/.cache/blood-wasm` | Where the results of `run` are kept. `run` refuses a `--dir` that contains it |

The first-run version does not leave out loads whose result is unused. In the optimised version, Clang may remove them. If a removed load was out of range, the program goes past a point where the specification says it should trap. To match the specification on whether it traps as well, use `BLOOD_WASM_STRICT=1`. With either setting, memory out of range is never touched. The values of global variables and memory after a trap are not defined in the optimised version.

What `compile` produces reads `WASM_DIRS` (`host::guest`, separated by newlines) and `WASM_ENV` (the names of the environment variables to show the guest, separated by commas) on start. To tune a standalone executable to a typical run, make one that records, run it, and pass the record on:

```sh
BLOOD_WASM_TIER=count just wasm-rt compile app.wasm app-count
WASM_COUNTS=app.counts ./app-count
just wasm-rt compile app.wasm app app.counts
```

## Tests

```sh
just wasm-rt-test        # on the CPU of this machine
just wasm-rt-test-arm    # on x86-64 Linux, AArch64 machine code in QEMU
```

Clone [testsuite](https://github.com/WebAssembly/testsuite), [component-model](https://github.com/WebAssembly/component-model) and [wasi-testsuite](https://github.com/WebAssembly/wasi-testsuite) (the `prod/testsuite-base` branch) into `../webassembly`, and install Clang, `wasm-tools` and the `wasm32-wasip2` target of Rust. `wasm-rt-test-arm` also needs `qemu-aarch64-static` and a libc for AArch64 (on Ubuntu, `qemu-user-static` and `libc6-dev-arm64-cross`).

For macOS, every PR that changes files of the Wasm runtime runs the same things as `wasm-rt-test` on [an Apple silicon Mac in GitHub Actions](../../.github/workflows/wasm-macos.yml).

Of the specification tests for core and components, 59,070 pass and 0 fail in all 4 combinations: x86-64 and AArch64, the first translation and the one through C. The remaining 5,905 are not run, because they use features that are not supported or for similar reasons.

Besides these, random modules made with `wasm-tools smith` were run with both translations, and the return values and the reasons for traps were compared. There were about 270,000 calls on x86-64 and about 60,000 on AArch64. This comparison found 2 bugs in which the translation through C produced invalid C, and both were fixed. It also found that Clang 18 gives a wrong answer when a float converted from an unsigned integer is read as narrower integer lanes, for example `i8x16.bitmask` of `f32x4.convert_i32x4_u`. The generated C now hides where such a value came from, which adds no instruction. In 2 other modules, calling a function again after a trap gave a different result: Clang had moved a write to a global variable past the store that trapped. The commands here end at a trap, so a program cannot notice this. Without the optimisation of Clang, the results were the same.

## Speed

With the other runtime as 1, by the geometric mean of the run time of 97 programs. Above 1, this package is faster.

| Compared with | Speed |
| --- | ---: |
| Wasmtime (Rust) | 1.80 |
| Wasmer (Rust) | 1.79 |
| WasmEdge (C++) | 1.57 |
| WAMR (C) | 1.37 |
| WAVM (C++) | 1.35 |

[How it was measured](../../bench/WASM.md), and [which ideas made it fast](../../docs/blood-wasm-perf.md).

## Licence

MIT. See [LICENSE](LICENSE).
