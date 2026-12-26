# tinytemplate

Small templates with only branches and loops.

A port of the Rust crate [`tinytemplate`](https://crates.io/crates/tinytemplate) 1.2.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@tinytemplate-v0.1.0 --path pkgs/tinytemplate
```

```blood
let t = tinytemplate.Templates.new()
t.add("hi", "Hi {{ for n in names }}{n}{{ if not @last }}, {{ endif }}{{ endfor }}!")?
t.render("hi", std.json.decode<std.json.Value>("{\"names\":[\"Mio\",\"<Rei>\"]}")?)? // => "Hi Mio, &lt;Rei&gt;!"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `render` | A table of 200 rows | `tinytemplate` 1.2.1 | 1.17 |
<!-- /speed -->

## Differences from the crate

`{{ if not }}` and a trailing `\`, which make the crate panic, are refused or treated as text. `@root` can be passed to `with` and `call` too, and `@index` and the like can have a formatter.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
