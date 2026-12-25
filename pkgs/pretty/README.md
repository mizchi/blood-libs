# pretty

A pretty printer that chooses where to break lines to fit a width (Wadler's method).

A port of the Rust crate [`pretty`](https://crates.io/crates/pretty) 0.12.5. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@pretty-v0.1.0 --path pkgs/pretty
```

```blood
let args: Vec<pretty.Doc> = [.Text("alpha"), .Text("beta")]
let items = pretty.join(args, .Concat([.Text(","), .Line]))
let call: pretty.Doc = .Group([.Text("f("), .Nest(2, [.Break, .Concat(items)]), .Break, .Text(")")])
pretty.render(call) // => "f(alpha, beta)"
pretty.render(call, 10) // => "f(\n  alpha,\n  beta\n)"
```

## Differences from the crate

Documents are written as values of an enum. No indentation is left on empty lines. An `Align` that draws nothing does not change the indentation of the line break before it. There are no functions that build a document from the current column (`column`, `width`), only `Align`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
