# sand

Falling particles in the style of Noita: sand, water, oil, lava, fire and explosions, with SIMD and threads. It needs only the standard library of Blood. It is not a port of an engine.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@sand-v0.1.0 --path pkgs/sand --caps Scheduler
```

`--caps Scheduler` lets it use threads.

```sh
just physics-demo sand > sand.png  # sand, water, oil, lava, gunpowder and an explosion
just physics-test                  # tests of `rigid` and `sand`
just physics-bench                 # measure only the Blood versions
```

[The measurements](../../bench/PHYSICS.md) compare it with existing engines.

## Falling particles

![Sand, water, lava and an explosion](../../docs/images/sand.png)

[`sand`](sand.blood) keeps each cell in 1 byte. The low 4 bits are the material, and the high 4 bits are its lifetime or a variation in colour. There are 16 materials, including air, fire, steam, smoke, oil, water, acid, lava, sand, embers, gunpowder, wood, stone and metal.

```blood
provide { std.tasks.PoolTasks } {
    let w = sand.World.new(640, 360, 1)  // width, height, random seed
    w.fill_rect(0, 340, 640, 360, sand.STONE)
    w.fill_circle(320, 80, 40, sand.SAND)
    w.explode(320, 300, 30, 4.0)
    w.step()
    let cell = w.get(320, 200)
}
```

- The only kind of movement is "swap 2 cells of different weight". Apart from reactions and explosions, particles are neither added nor lost.
- For each chunk of 32 × 32 cells, only the places that changed in the last tick and their surroundings are processed. When everything has stopped, the cost is almost 0.
- The 32 cells of a row move at the same time with SIMD. First everything falls, and then only the particles that are blocked move diagonally and sideways.
- If 256 or more chunks are moving and `BLOOD_THREADS` is 2 or more, the world is split into bands of 64 rows that run in parallel. The result is the same for any number of threads.

## Limits

- Falling particles have no velocity and fall 1 cell per tick (a mass that crosses the edge of a band can fall 2 cells).
- Speed was confirmed with AVX2 on x86-64. It has not been measured on other CPUs.

## Speed

With the other engine as 1, on one thread. Above 1, this package is faster.

| Compared with | Speed |
| --- | ---: |
| sandengine (Rust) | 13–42 |
| pixel-lab (Wasm) | 15–24 |

[How it was measured](../../bench/PHYSICS.md).

## Licence

MIT. See [LICENSE](LICENSE).
