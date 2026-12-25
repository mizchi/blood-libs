# cassowary

Solves linear constraints of different strengths. Suited to laying out the parts of a window: adding and removing constraints or changing values takes little work.

A port of the Rust crate [`cassowary`](https://crates.io/crates/cassowary) 0.3.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@cassowary-v0.1.0 --path pkgs/cassowary
```

```blood
let s = cassowary.Solver.new()
let (window, side, main) = (s.variable(), s.variable(), s.variable())
s.add([(side, 1.0), (main, 1.0), (window, -1.0)], .Equal, 0.0)?
s.add([(side, 1.0)], .AtLeast, 100.0)?
s.suggest(window, 800.0)?
s.value(side) + s.value(main) // => 800.0
```

## Differences from the crate

After refusing a constraint that cannot be met, the solution is as it was (the Rust version leaves traces that can upset later answers). When there are several solutions, the choice is always the same.
`suggest` also covers edit variables. Expressions cannot be built with operators.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
