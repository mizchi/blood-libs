# html_parser

Parses HTML into a tree by the same rules as browsers, and writes it back out.

A port of the Rust crates [`markup5ever`](https://crates.io/crates/markup5ever) 0.39.0 and [`html5ever`](https://crates.io/crates/html5ever) 0.39.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@html_parser-v0.1.1 --path pkgs/html_parser
```

```blood
let page = html_parser.parse("<title>t</title><p class=a>1 &amp; <b>2<p>3")
page.to_html() // => "<html><head><title>t</title></head><body><p class=\"a\">1 &amp; <b>2</b></p><p><b>3</b></p></body></html>"
let list = selectors.parse("p.a > b")?
let found = selectors.select(list, page, page.root() ?? 0)
[page.text(n) for n in found] // => ["2"]
html_parser.parse_fragment("<td>1<td>2", "tr").to_html() // => "<td>1</td><td>2</td>"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | A page of 40 KiB | `html5ever` 0.39.0 | 1.84 |
<!-- /speed -->

## Differences from the crates

The tree type is fixed and cannot be replaced. The input is taken all at once. No list of errors is produced. The contents of `<template>` are written out too.
The crate drops a BOM right after `</script>`. Its rule for dropping the newline after `<pre>` also misses a newline whose `;` was forgotten, as in `&#10`. Both follow the specification here.

## The name

Version 0.1.0 was called `html`. Blood 0.0.23 then added an official package of that name, which the official `http` depends on, so the two could not be in one project. The official `html` builds HTML safely and decodes character references, but does not parse a page into a tree. To move from `html` 0.1.0, change the name of the dependency and write `html_parser.` in place of `html.`.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
