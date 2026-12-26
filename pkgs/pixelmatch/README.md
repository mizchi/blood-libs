# pixelmatch

Counts and draws the pixels that differ between two RGBA8 images, with SIMD and threads. A port of the MoonBit library [mizchi/pixelmatch](https://github.com/mizchi/pixelmatch-mbt) 0.6.2, whose algorithm comes from [mapbox/pixelmatch](https://github.com/mapbox/pixelmatch).

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@pixelmatch-v0.1.0 --path pkgs/pixelmatch --caps Scheduler
```

`--caps Scheduler` lets it use threads.

## Comparing RGBA8 images with pixelmatch

```sh
just pixelmatch
just pixelmatch 640 480 a.rgba b.rgba
BLOOD_THREADS=4 just pixelmatch 640 480 a.rgba b.rgba
just pixelmatch 640 480 a.rgba b.rgba '{"threshold":0.05,"include_aa":true}' --diff > diff.rgba
```

The files hold R, G, B and A, 1 byte each, row by row from the top left. The input is width × height × 4 bytes. Normally it prints the number of pixels that differ, and with `--diff` it writes raw RGBA8 of the same size. Reading and writing PNG, correcting shifts and reporting on areas that differ are not included.

`Image.new` in [`pixelmatch`](pixelmatch.blood) borrows its input. `count` skips rows that match and allocates no memory for a difference image. `diff` returns the number of pixels that differ, the number left out as anti-aliasing, and the output bytes. The default threshold is 0.1. Anti-aliasing is shown in yellow and differences in red. With `diff_mask` on, everything but the differences is transparent.

`count` and `diff` use [SIMD](pixelmatch_simd.blood) on a single thread. [`count_parallel` and `diff_parallel`](pixelmatch_parallel.blood) split the same computation by rows. The CLI calls the parallel versions when given files. When using them from Blood, provide `std.tasks.PoolTasks` at the entry point.

```blood
let left: Vec<u8> = [0, 0, 0, 255, 255, 255, 255, 255]
let right: Vec<u8> = [255, 0, 0, 255, 255, 255, 255, 255]
let a = pixelmatch.Image.new(2, 1, left.view_of())?
let b = pixelmatch.Image.new(2, 1, right.view_of())?
provide { std.tasks.PoolTasks } {
    let opts = pixelmatch.Options { threshold: 0.1 }
    pixelmatch.count_parallel(a, b, opts)? // => 1
}
```

It runs on a single thread if the input has fewer than 65,536 pixels or only 1 row, or if the pool is 1 wide. The whole input is shared read-only, so the pixels needed to detect anti-aliasing can be read above and below the rows of a task as well. The outputs of the tasks do not overlap. See also [the results of `just ports-bench` and how they are measured](../../bench/PORTS.md).

## Speed

With the RGBA8 function of the original in MoonBit as 1, on one thread and an image of 1920 × 1080 (Apple M5). Above 1, the port is faster.

| What is measured | Speed |
| --- | ---: |
| Count the pixels that differ | 1.1–2.9 |
| Draw them too | 1.9–4.1 |

[How it was measured](../../bench/PORTS.md).

## Licence

MIT. See [LICENSE](LICENSE).
