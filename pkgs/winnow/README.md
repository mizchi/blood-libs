# winnow

Parsers for a syntax, built by combining small ones.

A port of the Rust crates [`winnow`](https://crates.io/crates/winnow) 1.0.5 and [`nom`](https://crates.io/crates/nom) 8.0.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@winnow-v0.1.0 --path pkgs/winnow
```

```blood
priv fn list(mut i: winnow.Input) -> Vec<u64> fails { winnow.Miss } {
    winnow.literal(mut i, "[")?
    let out = winnow.separated(mut i, 0, { mut i => try winnow.uint(mut i) }, { mut i => try winnow.literal(mut i, ",") })?
    winnow.literal(mut i, "]")?
    out
}
winnow.parse("[1,20,3]", { mut i => try list(mut i) })? // => [1, 20, 3]
let missed = match try winnow.parse("[1 2]", { mut i => try list(mut i) }) { .Ok(_) => "", .Err(e) => e.describe("[1 2]") }
missed // => "line 1, column 3: expected `]`"
```

## Differences from the crates

A failure is reported for the alternative that got furthest (winnow reports the last one). Partial input is not supported.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
