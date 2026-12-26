# linkify

The ranges of URLs and email addresses in text. Punctuation and brackets around them are left out.

A port of the Rust crate [`linkify`](https://crates.io/crates/linkify) 0.12.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@linkify-v0.1.1 --path pkgs/linkify
```

```blood
let text = "See http://example.org/a_(b), or mail mio@example.org."
[text[l.start..l.end].clone() for l in linkify.links(text)] // => ["http://example.org/a_(b)", "mio@example.org"]
linkify.links("example.org/x", linkify.Options { needs_scheme: false }).len() // => 1
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `links` | 70 KiB of text with 300 links | `linkify` 0.12.0 | 1.24 |
<!-- /speed -->

## Differences from the crate

Top-level names such as `みんな` and `рф`, a `#` without a path and `HTTP` in capitals are accepted too, and blanks such as U+3000 end a link.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
