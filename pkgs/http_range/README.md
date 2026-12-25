# http_range

Reads the `Range` header and turns it into ranges for the size of the file. Several ranges work too.

A port of the Rust crate [`http-range-header`](https://crates.io/crates/http-range-header) 0.4.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@http_range-v0.1.0 --path pkgs/http_range
```

```blood
let parts = http_range.resolve(http_range.parse("bytes=0-499, 1000-")?, 1200)?
[(p.start, p.end) for p in parts] // => [(0, 500), (1000, 1200)]
```

## Differences from the crate

An empty file has no range that can be answered (the crate returns 0..=0). Blanks around commas, leading zeros and the spelling `Bytes` are accepted, as in RFC 9110.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
