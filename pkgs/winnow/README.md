# winnow

Parsers for a syntax, built by combining small ones.

A port of the Rust crates [`winnow`](https://crates.io/crates/winnow) 1.0.5 and [`nom`](https://crates.io/crates/nom) 8.0.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@winnow-v0.1.1 --path pkgs/winnow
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

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `sum` | Evaluate 16 KiB of nested sums | `winnow` 1.0.5 | 0.97 |
<!-- /speed -->

## Differences from the crates

A failure is reported for the alternative that got furthest (winnow reports the last one). Partial input is not supported.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
