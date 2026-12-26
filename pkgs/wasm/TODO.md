# What to do next

As of 26 December 2026. The numbers come from [the measurements](../../bench/WASM.md) on x86-64 Linux unless noted. Within each section the most useful item comes first. Remove an item once it is done, and put what is worth knowing into the [README](README.md).

If only three things get done, these are the ones: [the record that can be cut off](#robustness), [the measuring tool](#measuring) and [the host of components](#speed-of-building).

## Robustness

- [ ] **Do not let two first runs share a record.** A counting run opens `$best.counts` with `O_TRUNC` (`fast_counters` in [`wasm_blob`](wasm_blob.blood)), and `prepare` in [`wasm_cli`](wasm_cli.blood) may be reading it at that moment. The optimised version is then tuned to a record that is empty or cut off. The result is still correct, only slower, and it stays in the cache. Write to a file of its own and rename it at the end. Done when a test with two overlapping first runs gives the same version as one run.
- [ ] **Check the compiled objects in the cache before linking them.** `compile` and `run` link `base-libc-*.o` and `base-runtime-*.o` as they find them (`ready_object`). They are put in place by renaming, so a build that stops halfway does no harm, but a damaged file is never noticed. Keep a hash next to each and build it again if it does not match.
- [ ] **Validate components.** Types are checked only as far as linking needs, so an invalid component may be accepted. Until then the README tells people to use `wasm-tools validate` first.

## Release

- [ ] **Raise the version and release.** `wasm` changed a lot since `wasm-v0.1.0`, and `python3 tools/tags.py` asks for a higher version. Old caches are simply not used any more, so nothing has to be migrated.

## Measuring

- [ ] **Put the tool that measures clock cycles into `bench/`.** All tables of run times come from it, but it is not in the repository, so nobody else can repeat them. `just wasm-rt-bench` takes the minimum time instead, which moved by up to 20%. What it has to do:
  - Run the programs in turns, pinned to one core.
  - Before and after each run, time 4,000 multiplications that each wait for the one before. That is 12,000 cycles on the CPUs used here. A loop of `dec` and `jnz` does not work: it takes twice as long when it crosses a cache line.
  - Then time a loop of 4 additions and a counter, which takes 1 cycle per turn when the core is free. If it takes 1.12 times as long or more, another virtual machine is on the same core, and the run is dropped. It is also dropped when the clock moved by more than 6%.
  - Report the median of the rest. Repeated this way, results agreed within about 0.5%.
- [ ] **Send the output of the programs to `/dev/null` in the first-run tables.** `hex-simd` writes 63 MB. Reading that through a pipe adds about 70 ms to every runtime (109 ms instead of 39 for the first run here), which makes the runtimes look closer than they are.
- [ ] **Measure the compile times and the async calls again.** They are from another CPU than all other tables.
- [ ] **Measure outside a virtual machine.** Half a millisecond of the last gain is `cpuid`, which is slow only in a virtual machine.

## Speed of building

Building the optimised version is the slowest part of the whole system. 42 programs take 48 seconds with a record.

- [ ] **Compile the host of components once.** A small core module with a record is built in 0.1 seconds, because the C of its WASI host is compiled once and linked (`runtime_source` in [`wasm_mix`](wasm_mix.blood)). A small component takes 0.6 seconds, because its host is compiled every time. The base for components already contains the same functions.
- [ ] **Split the largest function, or give it less to optimise.** Most of the time is spent waiting for one function that cannot be split. `tinygo-json` and `shootout-ed25519` take 4.2 seconds with a record, `sqlite3` 4.0 and `rust-template` 3.9.
- [ ] **Compile the base and the libc at the same time.** The first build after installing makes them one after the other: 0.65 and 0.25 seconds. This happens once per update, so the gain is small.

## Speed of the optimised version

- [ ] **Find out why a record makes some programs slower.** `shootout-ed25519` takes 1.16 times as long with a record, `shootout-fib2` 1.14 and `shootout-minicsv` 1.08. `run` always uses a record, so this is what people get.
- [ ] **Come closer to native C.** `shootout-ed25519` takes 1.67 times as long as the same C compiled directly, `matrix` 1.41, `ctype` 1.35, `seqhash` 1.24 and `keccak` 1.17. In `ed25519` the results of the products go through Wasm memory. The causes of the others are not known.
- [ ] **Look at what WAMR does better.** It takes 0.88 times as long in `shootout-base64` and 0.94 in `core1`, `core2` and `core5` of libsodium.

## Speed of the first run

- [ ] **Make the first-run code faster for TinyGo and for components.** Ratio to the optimised version: `tinygo-json` 1.63, `rust-wat` 1.47, `wat-bytecode-interp` 1.42, `rust-template` 1.34. The mean of the applications is 1.19. Small programs with a larger gap are `shootout-minicsv` (1.80), `blind-sig` (1.73) and `shootout-sieve` (1.53).
- [ ] **Shorten what comes before the program.** The smallest program takes 5 ms on its first run, and only 0.6 ms of that is its own work. `sqlite3` takes 40 ms, of which 25 are the program. Recording adds 1–3 ms.
- [ ] **Shorten later runs.** `run` takes 1.2 ms longer than starting the optimised executable directly. That is the start of the command and finding the version in the cache.

`shootout-gimli` has the largest gap (2.52), but it has more than 25 values in use at once. The optimised version keeps them in vectors, which a translation in one pass cannot do.

## AArch64 and macOS

Nothing has been measured there, so measure first.

- [ ] **Measure on real hardware.** AArch64 Linux has only been run in QEMU, and macOS only in GitHub Actions.
- [ ] **Record the first run.** Counting, tuning to a record and mixing in first-run code exist only on x86-64 Linux. Without them the optimised version is slower and takes longer to build.
- [ ] **Bring what x86-64 Linux got lately.** The small libc is only for x86-64, and skipping untouched pages works only on Linux.

## Features

The specification tests skip 5,905 assertions. What they would need:

| Feature | Assertions | Notes |
| --- | ---: | --- |
| memory64 | about 2,300 | Addresses no longer fit into the 8 GiB set aside for a memory, so every access needs a check, which costs speed |
| Text format | about 1,600 | Mostly errors in the text format, which `wasm-tools` reads. Nothing to do here |
| GC | about 1,000 | Needs typed references first, and a garbage collector |
| Typed function references | about 530 | Saves the type check of a call. A step towards GC |
| Exceptions | about 230 | The smallest step. C++ programs use them |
| Threads of the Component Model | about 230 | |

- [ ] **Exceptions**, then **typed function references**, then **GC**. This order gives something useful after each step. `hoot`, `splay` and `dart-deltablue` of Sightglass, which cannot be translated now, all need GC. `hoot` and `dart-deltablue` need exceptions as well.
- [ ] **`sockets` and `http` of WASI 0.3.** 30 of the official tests are left out because of them. A server cannot be written without them.

WASI 0.2 will not be extended.

## Tried before

- Marking the parts of the libc that need not be fast as small shortened its build by 0.09 seconds, once per update. Not kept.
- `memmove` with registers of 32 bytes instead of 64 was 1–3 ns slower for 65–256 bytes.
- Each extra segment in the executable is one more memory area for the kernel. With too many, `memory.grow` by 1 page went from about 500 ns to about 1,900. Measure it after changing the layout or the options for linking.
