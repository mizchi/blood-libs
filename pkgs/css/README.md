# css

The tokens of CSS, its rules and declarations, and `2n+1`.

A port of the Rust crate [`cssparser`](https://crates.io/crates/cssparser) 0.37.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@css-v0.1.1 --path pkgs/css
```

```blood
let rules = css.parse("@media print { a:hover { color: red ! important } }")
rules[0].at // => .Some("media")
css.to_css(rules[0].prelude) // => "print"
css.parse_nth("odd") // => .Some((2, 1))
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.09 |
| `tokenize` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.52 |
<!-- /speed -->

## Differences from the crate

Numbers keep the spelling they had, and `number` turns them into `f64` (the crate uses `f32`). Returns a tree instead of having you implement parser traits.

## Licence

MPL-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
