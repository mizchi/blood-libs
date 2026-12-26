# cassowary

Solves linear constraints of different strengths. Suited to laying out the parts of a window: adding and removing constraints or changing values takes little work.

A port of the Rust crate [`cassowary`](https://crates.io/crates/cassowary) 0.3.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@cassowary-v0.1.0 --path pkgs/cassowary
```

```blood
let s = cassowary.Solver.new()
let (window, side, main) = (s.variable(), s.variable(), s.variable())
s.add([(side, 1.0), (main, 1.0), (window, -1.0)], .Equal, 0.0)?
s.add([(side, 1.0)], .AtLeast, 100.0)?
s.suggest(window, 800.0)?
s.value(side) + s.value(main) // => 800.0
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `layout` | A row of 30 boxes, resized 20 times | `cassowary` 0.3.0 | 2.60 |
<!-- /speed -->

## Differences from the crate

After refusing a constraint that cannot be met, the solution is as it was (the Rust version leaves traces that can upset later answers). When there are several solutions, the choice is always the same.
`suggest` also covers edit variables. Expressions cannot be built with operators.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
