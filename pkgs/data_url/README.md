# data_url

Reads `data:` URLs by the same rules as browsers (WHATWG). `parse_mime` reads just the name of a type.

A port of the Rust crate [`data-url`](https://crates.io/crates/data-url) 0.3.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@data_url-v0.1.0 --path pkgs/data_url
```

```blood
let icon = data_url.parse("data:image/svg+xml;charset=UTF-8;base64,PHN2Zy8+#top")?
icon.mime.param("charset") // => .Some("UTF-8")
icon.data // => b"<svg/>".to_vec()
icon.fragment // => .Some("top")
```

## Differences from the crate

A newline in the middle of a `%`, as in `%4␊1`, is removed first (the crate reads before removing it). Parameter names are lowercased before looking for duplicates (the crate keeps both if the case differs).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
