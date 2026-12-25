# diagnostic

Error reports that point at places in the source text. Drawn in the same form as rustc.

A port of the Rust crate [`annotate-snippets`](https://crates.io/crates/annotate-snippets) 0.12.18. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@diagnostic-v0.1.0 --path pkgs/diagnostic
```

```blood
let source = "let a: u8 = \"x\";\n"
let label = diagnostic.Label { start: 12, end: 15, text: "expected `u8`" }
let code = diagnostic.Excerpt { source: source, labels: [label], path: "a.rs", line: 7 }
let error = diagnostic.Group { level: .Error, code: "E0308", title: "mismatched types", parts: [.Code(code)] }
diagnostic.render([error]) // => "error[E0308]: mismatched types\n --> a.rs:7:13\n  |\n7 | let a: u8 = \"x\";\n  |             ^^^ expected `u8`"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `render` | One error with 3 labels in 40 lines | `annotate-snippets` 0.12.18 | 0.27 |
<!-- /speed -->

## Differences from the crate

There are no suggested-fix diffs (`Patch`), no short form on one line, no form without graphics, and no custom names for levels. A position out of range or inside a character is moved back instead of causing a panic. Control characters in titles, labels and notes are all turned into visible symbols. Ranges that overlap always get different depths, and the line numbers are as wide as the last line shown needs. The middle of a long underline is cut only when that line has a single label.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
