# linkify

The ranges of URLs and email addresses in text. Punctuation and brackets around them are left out.

A port of the Rust crate [`linkify`](https://crates.io/crates/linkify) 0.12.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@linkify-v0.1.0 --path pkgs/linkify
```

```blood
let text = "See http://example.org/a_(b), or mail mio@example.org."
[text[l.start..l.end].clone() for l in linkify.links(text)] // => ["http://example.org/a_(b)", "mio@example.org"]
linkify.links("example.org/x", linkify.Options { needs_scheme: false }).len() // => 1
```

## Differences from the crate

Top-level names such as `みんな` and `рф`, a `#` without a path and `HTTP` in capitals are accepted too, and blanks such as U+3000 end a link.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
