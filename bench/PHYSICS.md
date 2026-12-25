# Measuring the physics engines

[How to use them, and how they are designed](../pkgs/rigid/README.md)

```sh
just physics-bench                     # only the Blood versions (about 15 seconds)
just physics-bench sand voxel          # choose which kinds
just physics-bench rigid2 rigid3 --threads 4 --box2d ../box2d --box3d ../box3d
just physics-bench --rounds 2 --rapier --js --label \
    --box2d ../box2d --box3d ../box3d --sandengine ../sandengine --pixel-lab ../pixel-lab
```

[The measuring script](physics.py) runs the Blood versions and the existing engines given as arguments in the same scenes. The results go to `dist/physics-bench.json`. With more `--rounds`, the round with the shortest mean is taken for each scene. [The harnesses](physics) for the existing engines match [the scenes on the Blood side](physics.blood) in the number, size, position and friction of the bodies.

## Conclusions

The goal was "10 times as fast as what exists". Apart from the rows that say "4 threads each", both sides ran on 1 thread, and the time per step was compared.

| Kind | Compared with | Ratio | 10 times |
|---|---|---:|---|
| Falling particles | sandengine (Rust) | 13–42× | Reached |
| Falling particles | pixel-lab (wasm SIMD / only the moving area) | 24× / 15× | Reached |
| Voxels | Voxel shapes in Rapier (Rust) | 190× | Reached |
| Splitting off voxels | cc3d / SciPy, labelling only | 4.7× / 11× | Not reached against cc3d |
| 2D rigid bodies | matter.js, planck, Rapier (wasm) | 31–440× | Reached |
| 2D rigid bodies | Rapier (Rust) | 9.3–12.9× | Depends on the scene |
| 2D rigid bodies | Box2D v3 (C), always solving everything | 3.0–3.3× | Not reached |
| 2D rigid bodies | Box2D v3 (C), resting when stopped | 3.4–9.4× | Not reached |
| 2D rigid bodies | Box2D v3 (C), 4 threads each | 2.4–6.3× | Not reached |
| 3D rigid bodies | Rapier (wasm), cannon-es | 24–430× | Reached |
| 3D rigid bodies | Rapier (Rust) | 9.8–11.8× | Depends on the scene |
| 3D rigid bodies | Box3D (C), always solving everything | 4.0–4.7× | Not reached |
| 3D rigid bodies | Box3D (C), resting when stopped | 5.5–13.1× | Only the pyramid of 100 layers |
| 3D rigid bodies | Box3D (C), 4 threads each | 3.4–8.4× | Not reached |

Box2D v3 and Box3D have the same kind of design, which solves coloured contacts with SIMD, and are already well optimised. In `pyramid100` in 2D, the Blood version spends about 3/4 of its time on the iterations over contacts. No way has been found to reach 10 times with the same 4 substeps on 1 thread and without resting. Adding threads speeds up the others about as much, so the gap does not widen when the numbers of threads are equal.

## Conditions

- Intel Xeon 2.10 GHz (virtual machine, 4 cores), Linux, Blood 0.0.22 `--release --opt 3`.
- Box2D `1b7aa84` and Box3D `804557e` are built with the Release settings of Clang. They detect AVX2 at run time and use their 8-lane versions. `subStepCount` is 4, the same as in the Blood versions.
- Rapier 0.34.0 uses `simd-stable`, LTO and `target-cpu=x86-64-v3`, with the default number of iterations. The wasm versions are 0.21.0 of `@dimforge/rapier2d-compat` and `rapier3d-compat`.
- matter-js 0.20.0, planck 1.4.2, cannon-es 0.20.0, Node.js 24.
- sandengine `ade2c25`, pixel-lab `acde968`.
- 1 thread, except in the sections called "Several threads". Steps of 1/60 second. Means over 600 steps. Only for the JavaScript engines, the median of the first 30 steps was compared with the median of the Blood version.
- Rigid bodies are measured in two ways. In rows with nothing after the name, sleeping was off in every engine. In `+rest` rows, resting in the Blood version and sleeping in Box2D and Box3D were on.
- Rigid bodies were run for 5 rounds and the rest for 3, and the fastest round was taken for each scene. On this machine, even the same executable varies by about 50% with the time of day.

## Rigid bodies

Mean per step (ms). `pyramid100` stacks 5,050 boxes of 1 m in 100 layers. `pile5000` drops 5,000 bodies in random orientations into a frame (in 3D, 1 in 4 is a ball).

| 2D | Blood | Box2D v3 | Rapier |
|---|---:|---:|---:|
| pyramid40 | 0.088 | 0.259 | 0.851 |
| pyramid100 | 0.699 | 2.288 | 9.052 |
| pile5000 | 0.699 | 2.265 | 6.497 |
| pyramid40+rest | 0.012 | 0.051 | |
| pyramid100+rest | 0.252 | 2.376 | |
| pile5000+rest | 0.718 | 2.412 | |

| 3D | Blood | Box3D | Rapier |
|---|---:|---:|---:|
| pyramid40 | 0.206 | 0.971 | 2.265 |
| pyramid100 | 2.139 | 8.603 | 21.027 |
| pile5000 | 2.429 | 10.235 | 28.673 |
| pyramid40+rest | 0.028 | 0.167 | |
| pyramid100+rest | 0.656 | 8.606 | |
| pile5000+rest | 1.888 | 10.317 | |

The difference in `pyramid100+rest` is large because resting works differently. The Blood version puts bodies to rest one by one as they stop, and all of them are resting by step 350 in 2D and step 300 in 3D. Box2D and Box3D put nothing to rest until all connected bodies have stopped, so everything was still awake at the end of the 600 steps. This ratio therefore depends on how many steps are measured. Once everything is resting, a step takes about 0.04 µs in the Blood version and about 0.4 µs in Box2D and Box3D.

In `pile5000`, bodies keep falling for a long time, so resting has little effect. At step 300, 12 bodies were resting in 2D and 502 in 3D. At step 600 it was 2,287 and 4,799.

| pyramid100 (median) | 2D | 3D |
|---|---:|---:|
| Blood | 0.664 | 2.025 |
| matter.js | 21.084 | |
| planck | 290.531 | |
| Rapier (wasm) | 20.525 | 49.602 |
| cannon-es | | 872.394 |

It was also checked that speed was not bought with accuracy. The values are those after 600 steps.

- The top of `pyramid100` is at 98.77 m in 2D (Box2D 98.76 m) and 98.83 m in 3D (Box3D 98.82 m). With resting it is 98.77 m and 98.82 m.
- The deepest overlap in `pile5000` in 2D is 0.270 m without resting and 0.300 m with it. Box2D has 0.248 m, so the Blood version is slightly deeper.
- In `pyramid100` in 3D, the pyramid of Rapier (Rust) collapsed on the way, so that row does not compare the same states. matter.js also collapses after 30 steps, so only the time before that is measured.

### Several threads

Mean per step (ms). The number of threads is set with `BLOOD_THREADS` for the Blood versions and with `workerCount` for Box2D and Box3D. The columns for 1 thread were measured again on the same day, so they differ slightly from the tables above.

| 2D | Blood, 1 thread | 2 threads | 4 threads | Box2D, 1 thread | 2 threads | 4 threads | Ratio (4 threads each) |
|---|---:|---:|---:|---:|---:|---:|---:|
| pyramid40 | 0.087 | 0.079 | 0.080 | 0.280 | 0.281 | 0.230 | 2.9 |
| pyramid100 | 0.591 | 0.407 | 0.238 | 2.152 | 1.344 | 0.848 | 3.6 |
| pile5000 | 0.656 | 0.555 | 0.397 | 2.147 | 1.738 | 1.196 | 3.0 |
| pyramid40+rest | 0.012 | 0.015 | 0.017 | 0.051 | 0.050 | 0.042 | 2.4 |
| pyramid100+rest | 0.219 | 0.180 | 0.134 | 2.152 | 1.334 | 0.839 | 6.3 |
| pile5000+rest | 0.678 | 0.608 | 0.441 | 2.204 | 1.796 | 1.224 | 2.8 |

| 3D | Blood, 1 thread | 2 threads | 4 threads | Box3D, 1 thread | 2 threads | 4 threads | Ratio (4 threads each) |
|---|---:|---:|---:|---:|---:|---:|---:|
| pyramid40 | 0.218 | 0.161 | 0.156 | 0.938 | 0.775 | 0.603 | 3.9 |
| pyramid100 | 1.765 | 1.084 | 0.554 | 7.293 | 4.107 | 2.339 | 4.2 |
| pile5000 | 2.027 | 1.476 | 0.957 | 8.856 | 5.366 | 3.627 | 3.8 |
| pyramid40+rest | 0.028 | 0.028 | 0.031 | 0.168 | 0.136 | 0.108 | 3.4 |
| pyramid100+rest | 0.548 | 0.402 | 0.274 | 7.348 | 4.092 | 2.314 | 8.4 |
| pile5000+rest | 1.653 | 1.441 | 1.023 | 8.926 | 5.536 | 3.561 | 3.5 |

- The pyramid of 5,050 boxes became 2.5 times as fast in 2D and 3.2 times in 3D with 4 threads. That is about the same gain as Box2D with 2.5 times and Box3D with 3.1 times. The pile (`pile5000`) gained 1.7 and 2.1 times, less than Box2D with 1.8 and Box3D with 2.4.
- Against Box2D and Box3D on 1 thread, the Blood version on 4 threads is 3.5–9.1 times as fast in 2D and 6.0–13.2 times in 3D, without resting.
- `pyramid40` has 820 moving bodies, which makes only 2 bands, so more than 2 threads do not make it faster. In `+rest`, where most of it rests, waking the threads costs more than it saves, and it is slower than 1 thread.
- When two programs with 4 threads each compete for the 4 cores, `pyramid100` slows down to 0.70 ms in 2D and 1.57 ms in 3D, no better than with 1 thread.
- With 1 thread, `World2` and `World3` are used, and with 2 or more, `Bands2` and `Bands3`. Because of the work of dividing into bands, the total computation grows by about 20% for the pyramids in 2D and 3D, and by about 40% for the pile in 3D.

Dividing into bands does not change how things stack. The top of `pyramid100` is at 98.79 m in 2D and 98.83 m in 3D. The deepest overlap in `pile5000` in 2D is 0.279 m and 0.251 m (without and with resting). In `pile5000` in 3D it is 0.187 m and 0.225 m, deeper than 0.156 m and 0.131 m with 1 thread.

## Falling particles

Mean per tick (ms).

| Scene | Blood | sandengine | Ratio |
|---|---:|---:|---:|
| 640 × 360 circle | 0.0116 | 0.291 | 25 |
| 640 × 360 hourglass | 0.0173 | 0.229 | 13 |
| 640 × 360 dam | 0.0053 | 0.119 | 22 |
| 1280 × 720 circle | 0.0337 | 1.148 | 34 |
| 1280 × 720 hourglass | 0.0322 | 0.655 | 20 |
| 1280 × 720 dam | 0.0135 | 0.565 | 42 |

| Initial layout of pixel-lab | Blood | js | wasm-simd | wasm-active |
|---|---:|---:|---:|---:|
| 512 × 320 | 0.0258 | 0.998 | 0.606 | 0.402 |
| 1024 × 640 | 0.1030 | 4.231 | 2.426 | 1.536 |

Even the 1280 × 720 scene (`storm`), where sand and water fill half the screen and everything keeps moving, takes only 0.184 ms. Each engine has its own rules, so the exact arrangement of the particles does not match.

## Voxels

| Scene | What happens | Blood mean | Rapier mean |
|---|---|---:|---:|
| rubble200 | 200 chunks of 448 voxels are dropped into a well | 0.403 ms | 76.504 ms |
| rubble1000 | 1,000 of the same chunks (448,000 voxels) | 4.114 ms | Not measured |
| building | A building of about 86,000 voxels is broken with 3 wrecking balls | 0.610 ms (95th percentile 1.563 ms) | Cannot break things |

`rubble200` settles about 6% more loosely in the Blood version (mean height 3.75 m, against 3.53 m in Rapier). The Blood version came to a stop by step 400.

Blowing a small hole in a floor of the building before it breaks (`split`) takes a median of 0.238 ms. That includes deciding what shatters, finding connected parts, cutting them out and computing mass. Labelling the connected components of the same shape alone takes cc3d 1.117 ms and SciPy 2.667 ms.

### Several threads

Time per step with `step_parallel` (ms). Of 5 rounds, the one with the smallest mean was taken. The columns for 1 thread were measured again on the same day, so they differ slightly from the table above.

| Scene | Mean, 1 thread | 2 threads | 4 threads | Speed against 1 thread | 95th percentile, 1 thread | 4 threads | Speed against 1 thread |
|---|---:|---:|---:|---:|---:|---:|---:|
| rubble200 | 0.451 | 0.366 | 0.298 | 1.5× | 1.378 | 0.541 | 2.5× |
| rubble1000 | 4.239 | 2.420 | 1.430 | 3.0× | 8.282 | 2.608 | 3.2× |
| building | 0.728 | 0.553 | 0.359 | 2.0× | 1.746 | 0.813 | 2.1× |

- Heavy steps, in which chunks hit one after another, shrink more than the mean. Steps after things have settled are light and have little work to share.
- In every scene, the final state is the same for any number of threads.
- Solving the contacts is also shared when there are 1,200 or more contact surfaces. Run in turns with a version that shared only the detection, `rubble1000` got 13–17% faster with 4 threads. `rubble200` and `building` have few surfaces and are mostly solved by 1 thread, so they do not change.
- Finding pairs that have come close, and preparing to assign the bodies to bands, run on 1 thread. In `rubble1000` they take about 10% of a step with 4 threads.
- In a well with 32 or fewer chunks there is little to detect, and it runs mostly on 1 thread even if 4 are allowed, so it takes the same time as `step`. With 64 chunks, 0.12 ms becomes 0.09 ms.
- With 4 threads squeezed onto 1 core, it is 20–40% slower than with 1 thread.

[maul3d](https://github.com/rawframe-project/maul3d), an engine in C that can break voxels, was neither built nor measured.

## What worked

- Writing the conversion between the order of the bodies and the order of the 8 lanes as a rearrangement of bytes. LLVM no longer breaks it up element by element. The iterations got about 30% faster in 2D, and the number of instructions in the 3D iterations fell by 30–40%.
- Putting stopped bodies to rest one by one.
- Carrying over the impulses of the previous step as a sum for each body, instead of applying them again contact by contact.
- Solving a 3D contact surface 2 points at a time, and using a separate formula for balls, which have a single contact point.
- With several threads, giving each thread the same band every time, and letting it help with another band only after a long wait. When they helped right away, the data of the bands moved back and forth between cores and the total computation grew by 20%.
- For voxels, running collision detection at the same time as the search for places that break, and undoing and repeating the detection only when something is found to break. Even in `building` that happens about once in 7 steps, and threads are now woken once per step instead of 3 times.
- Dividing the voxel pairs into somewhat more than 100 segments, and giving each thread the same segments every time. Assigning colours to contact surfaces is left to the thread that solves them. Compared with threads taking the next segment as they become free, a step of `rubble200` with 4 threads went from 0.38 ms to 0.29 ms.
- When solving voxel contacts in bands, moving the edges of the bands a little at a time to match the number of contact surfaces in the previous step. Compared with splitting the bodies evenly, a step of `rubble1000` with 4 threads went from 1.57 ms to 1.48 ms.
- Removing denormal numbers from the computation of precession (gyroscopic motion). For bodies about to stop, they made updating positions about 3 times as slow.

## Tried but not adopted

- Running rigid bodies in parallel colour by colour, with everyone waiting for everyone each time. Forking and joining take 20–60 µs each time if there is a gap in between, which does not pay off for about 5,000 bodies. With bands, 1 or 2 forks per step are enough, and only neighbours wait for each other.
- Placing the edges of the bands for rigid bodies by the number of contacts. The number changes a lot while things pile up, and this was slower than going by the number of bodies that are awake.
- Solving voxel contacts in bands even when there are few surfaces. Going down to 300 per band meant more bundles that do not fill the 8 lanes and more waiting at the seams, and `rubble200` got more than 10% slower even with 4 threads.
- Remembering, for pairs that do not touch, "how much closer they have to get before they can touch", to skip detection. It worked for voxels, but for boxes and balls the detection itself is cheap, and the difference was lost in the noise.
- Aligning the rows of contacts to cache lines, LTO, and changing how many steps ahead the AABBs look. The differences were lost in the noise.
