# rigid

Rigid bodies in 2D and 3D, and breakable voxels in 3D, with SIMD and threads. It needs only the standard library of Blood. It is not a port of an engine.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@rigid-v0.1.0 --path pkgs/rigid --caps Scheduler
```

`--caps Scheduler` lets it use threads.

```sh
just physics-demo rigid2 > rigid2.png  # shoot a ball into a pyramid
just physics-demo voxel > voxel.png    # hit a building with a wrecking ball, then blow up its base to topple it
just physics-test                      # tests of `rigid` and `sand`
just physics-bench                     # measure only the Blood versions
```

[The measurements](../../bench/PHYSICS.md) compare it with existing engines.

## 2D rigid bodies

![A ball is shot into a pyramid](../../docs/images/rigid2.png)

[`World2`](rigid2d.blood) has a single shape, "a box with rounded corners", which stands for boxes, circles and capsules.

```blood
let w = rigid.World2.new(0.0, -10.0)
let _ = w.add(rigid.Body2.fixed(0.0, -1.0, 50.0, 1.0))
let box = w.add(rigid.Body2.box(0.0, 5.0, 0.5, 0.5))
let ball = w.add(rigid.Body2 { restitution: 0.5, ..rigid.Body2.circle(2.0, 5.0, 0.4) })
w.pin(box, ball, 1.0, 5.0)  // join 2 bodies at a point
w.step(1.0 / 60.0)
let (x, y) = w.position(box)
```

## 3D rigid bodies

[`World3`](rigid3d.blood) handles boxes and balls. It is used in the same way as in 2D: `add` a `Body3.box`, `Body3.ball` or `Body3.fixed`. The number of a body taken out with `remove` is used again.

2D and 3D are built in the same way.

- Contacts are divided into colours in which "no body appears twice", and bundled 8 pairs at a time. From collision detection through the iterations to updating positions, the 8 lanes of AVX2 are used as they are.
- 1 step is cut into 4, and the same idea as [Soft Step in Box2D v3](https://box2d.org/posts/2024/02/solver2d/) is repeated: "solve with weak springs → advance → solve again without springs".
- Pairs that only overlap in their AABBs with a margin wait in a queue, and get a colour once they touch.
- Contact surfaces that have hardly moved relative to each other are reused instead of being made again (the same idea as [Contact Recycling in Box2D and Box3D](https://box2d.org/posts/2026/10/contact-recycling/)).
- The impulses of the previous step are not applied again contact by contact. Their sum for each body is added to its velocity at the start of the next step. When a contact surface has been made again, only the difference is added.
- For a 3D contact surface, the 4 points are solved 2 at a time. A ball has a single contact point, so it is solved with a short formula of its own.
- Converting between the order of the bodies and the order of the 8 lanes is written as a rearrangement of bytes (`u8x32.swizzle`). With `f32x8.from_array` it is broken up element by element and takes about 3 times as many instructions.

### Resting

Bodies that have stopped are put to rest one by one, and contacts between resting bodies are not solved. Many existing engines put nothing to rest until every body in a connected group (an island) has stopped.

- For a resting body, the sum of the impulses it receives from neighbours that are still moving goes on being computed. It wakes up if the sum changes by about 10% from when it came to rest, or if something hits it hard. This is also how things start to move when a support is taken away, or when a load is put on gently.
- `w.resting()` tells how many are resting. With `w.rest = false`, nothing is put to rest.

### Several threads

[`Bands2`](bands2d.blood) and [`Bands3`](bands3d.blood) are used in the same way as `World2` and `World3`, but run `step` on several threads.

```blood
provide { std.tasks.PoolTasks } {
    let w = rigid.Bands3.new(0.0, -10.0, 0.0)  // Bands3.of(world) takes over a world you already have
    let _ = w.add(rigid.Body3.fixed(0.0, -1.0, 0.0, 100.0, 1.0, 100.0))
    for i in 0..5000u64 { let _ = w.add(rigid.Body3.box((i % 50).to_f32(), (i / 50).to_f32() + 0.5, 0.0, 0.5, 0.5, 0.5)) }
    w.step(1.0 / 60.0)
    let world = rigid.Bands3.into_world(move w)  // back to a single world
}
```

- With 800 or more moving bodies, the world is cut into up to 8 bands along the axis on which the bodies spread the furthest, and each band has its own `World2` or `World3`. With fewer than 800 it is not divided, and runs on 1 thread.
- Contacts between neighbouring bands are solved by a "seam", using copies of the bodies on both sides. Only neighbours wait for each other. All of them wait for everyone only while bands that are not neighbours touch.
- The number of threads is set by the environment variable `BLOOD_THREADS` or by `w.threads`. Changing it does not change a single bit of the result. The order in which contacts are solved is different, though, so the result differs slightly from that of `World2` and `World3`.
- Keeping things divided has a cost, so on 1 thread `World2` and `World3` are faster.
- With more threads than free cores, the waiting gets longer and it can be slower than 1 thread. If other work such as drawing runs at the same time, lower `threads` by that much.

## Breakable voxels

![A building is hit by a wrecking ball and blown up at its base](../../docs/images/voxel.png)

[`VoxelWorld`](voxel.blood) runs on top of `World3` and can be used together with boxes and balls. Places that are hit hard shatter, and parts that are no longer connected start moving as separate bodies.

```blood
let w = rigid.VoxelWorld.new(0.1, 0.0, -10.0, 0.0)  // size of a voxel (m), gravity
let _ = w.add_body(rigid.Body3.fixed(0.0, -1.0, 0.0, 50.0, 1.0, 50.0))
let wall = rigid.Model.block(40, 30, 4)
wall.fill((15, 10, 0), (25, 20, 4), false)  // cut out a window
let id = w.add(wall, rigid.Voxels { x: 0.0, y: 1.5, z: 0.0, rooted: true, strength: 12.0 })
let _ = w.add_body(rigid.Body3 { vz: 30.0, density: 8.0, ..rigid.Body3.ball(0.0, 0.6, -5.0, 0.4) })
w.explode(1.5, 1.0, 0.0, 0.5, 6.0)  // position, radius, speed at which fragments fly off
w.step(1.0 / 60.0)
```

- How much shatters depends on the energy lost in the collision and on `strength` (m/s), the strength of the material. A place that carries more weight than it can bear for 2 steps in a row is crushed as well.
- A shape holds each row in a single 64-bit integer. Finding connected parts and computing mass and inertia are all done with bit operations on rows.
- For collision detection, small balls of 0.25 voxels are placed on the voxels at the edge and tested against the grid of the other body. From how far the two can move relative to each other, it works out "how long until this needs to be looked at again", and skips pairs that cannot touch.
- For drawing, use `model(i)` and `lattice(i)`. They give the shape, and the origin and 3 axes of the grid in world coordinates.
- Calling `step_parallel` instead of `step` runs on several threads. Call it inside `provide { std.tasks.PoolTasks }`. The result does not differ from `step` by a single bit, so you can switch between them at any time.
- `step_parallel` shares out collision detection, the search for places that break, and solving the contacts. For solving, if there are 1,200 or more contact surfaces, the bodies are divided into up to 4 bands. With fewer, 1 thread solves them. In steps with little work, it uses fewer threads by itself. The upper limit is set by the environment variable `BLOOD_THREADS` or by `w.threads`.

## Limits

- A body can be up to 62 voxels wide (in x). There is no limit on height and depth.
- A building fixed to the ground does not fall as long as it is connected. Bending and breaking under its own weight is not computed.
- Rigid bodies can only be boxes, circles and capsules (2D) or boxes and balls (3D). There are no convex polygons or meshes. There are no joints in 3D.
- Blowing up and splitting off voxels runs on 1 thread. `Bands2.pin` puts a world divided into bands back into one first, so calling it every step is slow. Bodies joined together and bodies in a `VoxelWorld` are not put to rest.
- Speed was confirmed with AVX2 on x86-64. It has not been measured on other CPUs.

## Speed

With the other engine as 1, on one thread. Above 1, this package is faster.

| What is measured | Compared with | Speed |
| --- | --- | ---: |
| 2D | Rapier (Rust) | 9.3–12.9 |
| 2D | Box2D v3 (C) | 3.0–9.4 |
| 3D | Rapier (Rust) | 9.8–11.8 |
| 3D | Box3D (C) | 4.0–13.1 |
| Voxels | Voxel shapes in Rapier (Rust) | 190 |

[How it was measured](../../bench/PHYSICS.md).

## Licence

MIT. See [LICENSE](LICENSE).
