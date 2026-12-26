# pretty

A pretty printer that chooses where to break lines to fit a width (Wadler's method).

A port of the Rust crate [`pretty`](https://crates.io/crates/pretty) 0.12.5. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@pretty-v0.1.1 --path pkgs/pretty
```

```blood
let args: Vec<pretty.Doc> = [.Text("alpha"), .Text("beta")]
let items = pretty.join(args, .Concat([.Text(","), .Line]))
let call: pretty.Doc = .Group([.Text("f("), .Nest(2, [.Break, .Concat(items)]), .Break, .Text(")")])
pretty.render(call) // => "f(alpha, beta)"
pretty.render(call, 10) // => "f(\n  alpha,\n  beta\n)"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `render` | Nested calls, 100 columns | `pretty` 0.12.5 | 0.72 |
<!-- /speed -->

## Differences from the crate

Documents are written as values of an enum. No indentation is left on empty lines. An `Align` that draws nothing does not change the indentation of the line break before it. There are no functions that build a document from the current column (`column`, `width`), only `Align`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
