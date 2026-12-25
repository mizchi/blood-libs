# handlebars

Handlebars templates. Supports partials, inline partials, `else if`, `as |x i|`, `~` and helpers of your own.

A port of the Rust crate [`handlebars`](https://crates.io/crates/handlebars) 6.4.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@handlebars-v0.1.0 --path pkgs/handlebars
```

```blood
let h = handlebars.Handlebars.new()
h.add("row", "<li>{{name}}{{#unless @last}};{{/unless}}</li>\n")?
h.add("list", "<ul>\n{{#each users}}\n  {{> row}}\n{{else}}\n  none\n{{/each}}\n</ul>")?
let data = std.json.decode<std.json.Value>("{\"users\":[{\"name\":\"Mio\"},{\"name\":\"A&B\"}]}")?
h.render("list", data)? // => "<ul>\n  <li>Mio;</li>\n  <li>A&amp;B</li>\n</ul>"
```

## Differences from the crate

Where the crate disagrees with handlebars.js 4, the latter is followed. An array prints as `1,2` and an object as `[object Object]`. `if` takes an empty object as true. `{{^x}}…{{/x}}`, `{{#x}}…{{/x}}` and `xs.length` work. Only partials that take up a line of their own are indented. In strings, a backslash works only before a quote. There are no array or object literals in templates, no `log`, and no decorators of your own.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
