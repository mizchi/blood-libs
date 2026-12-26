# roff

Builds man pages.

A port of the Rust crate [`roff`](https://crates.io/crates/roff) 1.1.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@roff-v0.1.0 --path pkgs/roff
```

```blood
let page = roff.Roff.new()
page.control("TH", ["tool", "1"])
page.text([.Bold("tool"), .Roman(" [--help]")])
page.render().ends_with(".TH tool 1\n\\fBtool\\fR [\\-\\-help]\n") // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `render` | 2,000 pieces of text | `roff` 1.1.1 | 5.03 |
<!-- /speed -->

## Differences from the crate

The crate does not escape a `.` at the start of the line right after `.br` (it turns into a command). Quotes inside arguments and empty arguments are written correctly too.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
