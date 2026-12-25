# textwrap

Wraps paragraphs.

A port of the Rust crate [`textwrap`](https://crates.io/crates/textwrap) 0.16.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@textwrap-v0.1.0 --path pkgs/textwrap
```

```blood
let options = textwrap.Options.new(10)
textwrap.wrap("To be, or not to be: that is the question", options) // => ["To be,", "or not to", "be: that", "is the", "question"]
textwrap.dedent("  a\n    b\n") // => "a\n  b\n"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `first_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 0.97 |
| `optimal_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 1.02 |
<!-- /speed -->

## Differences from the crate

Width is counted per grapheme. Line break positions follow the newer Unicode version. There are no custom word separators and no hyphenation from dictionaries.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
