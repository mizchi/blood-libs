# heck

Changes the case style of names: `snake_case`, `UpperCamelCase`, `kebab-case` and five more. A port of the Rust crate [`heck`](https://crates.io/crates/heck) 0.5.0 to [Blood](https://blood-lang.org/), written for Blood 0.0.23. It has no dependencies and asks for no capabilities.

```sh
blood pkg add github:mizchi/blood_libs@heck-v0.1.1 --path pkgs/heck
```

```blood
heck.snake_case("XMLHttpRequest") // => "xml_http_request"
heck.shouty_snake_case("XMLHttpRequest") // => "XML_HTTP_REQUEST"
heck.kebab_case("XMLHttpRequest") // => "xml-http-request"
heck.shouty_kebab_case("XMLHttpRequest") // => "XML-HTTP-REQUEST"
heck.lower_camel_case("xml http-request") // => "xmlHttpRequest"
heck.upper_camel_case("xml http-request") // => "XmlHttpRequest"
heck.title_case("xml http-request") // => "Xml Http Request"
heck.train_case("xml http-request") // => "Xml-Http-Request"
```

`heck.words(s)` gives the words themselves, as views into `s`.

```blood
heck.words("XMLHttpRequest2").len() // => 3
```

Words end at anything that is not a letter or a digit, between a lower-case and an upper-case letter (`camel|Case`), and before the last capital of a run (`XML|Http`). Digits stay with the letters before them.

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `camel` | 1,000 names to UpperCamelCase | `heck` 0.5.0 | 3.27 |
| `snake` | 1,000 names to snake_case | `heck` 0.5.0 | 3.20 |
<!-- /speed -->

## Differences from the crate

- The styles are functions, not traits, and there are no `As…` wrappers for formatting.
- Letters whose upper or lower case has no counterpart can come out differently, because the Unicode versions differ.

[A script](../../tests/crates/check.py) compares the output with that of the crate for the same generated input.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
