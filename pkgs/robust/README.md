# robust

Decides the orientation of points, and whether a point is inside a circle or sphere, without being misled by rounding errors (Shewchuk's predicates).

A port of the Rust crate [`robust`](https://crates.io/crates/robust) 1.2.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@robust-v0.1.1 --path pkgs/robust
```

```blood
robust.orient2d([0.0, 0.0], [1.0, 1.0], [2.0, 2.0]) // => 0.0
assert robust.in_circle([1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -0.9999999999999999]) > 0.0
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `orient2d` | 10,000 triangles, half of them almost flat | `robust` 1.2.0 | 1.99 |
<!-- /speed -->

## Differences from the crate

There are only two stages, a fast estimate and an exact computation. The signs are the same. The magnitude is approximate on both sides and may not agree.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
