# http_range

Reads the `Range` header and turns it into ranges for the size of the file. Several ranges work too.

A port of the Rust crate [`http-range-header`](https://crates.io/crates/http-range-header) 0.4.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@http_range-v0.1.1 --path pkgs/http_range
```

```blood
let parts = http_range.resolve(http_range.parse("bytes=0-499, 1000-")?, 1200)?
[(p.start, p.end) for p in parts] // => [(0, 500), (1000, 1200)]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 1,000 headers | `http-range-header` 0.4.2 | 1.08 |
<!-- /speed -->

## Differences from the crate

An empty file has no range that can be answered (the crate returns 0..=0). Blanks around commas, leading zeros and the spelling `Bytes` are accepted, as in RFC 9110.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
