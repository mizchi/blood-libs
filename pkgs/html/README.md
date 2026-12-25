# html

Parses HTML into a tree by the same rules as browsers, and writes it back out.

A port of the Rust crates [`markup5ever`](https://crates.io/crates/markup5ever) 0.39.0 and [`html5ever`](https://crates.io/crates/html5ever) 0.39.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@html-v0.1.0 --path pkgs/html
```

```blood
let page = html.parse("<title>t</title><p class=a>1 &amp; <b>2<p>3")
page.to_html() // => "<html><head><title>t</title></head><body><p class=\"a\">1 &amp; <b>2</b></p><p><b>3</b></p></body></html>"
let list = selectors.parse("p.a > b")?
let found = selectors.select(list, page, page.root() ?? 0)
[page.text(n) for n in found] // => ["2"]
html.parse_fragment("<td>1<td>2", "tr").to_html() // => "<td>1</td><td>2</td>"
```

## Differences from the crates

The tree type is fixed and cannot be replaced. The input is taken all at once. No list of errors is produced. The contents of `<template>` are written out too.
The crate drops a BOM right after `</script>`. Its rule for dropping the newline after `<pre>` also misses a newline whose `;` was forgotten, as in `&#10`. Both follow the specification here.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
