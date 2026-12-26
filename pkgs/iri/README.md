# iri

Reads the URIs of RFC 3986 and the IRIs of RFC 3987, resolves relative references and normalizes.

A port of the Rust crate [`iri-string`](https://crates.io/crates/iri-string) 0.7.16. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@iri-v0.1.1 --path pkgs/iri
```

```blood
let base = iri.parse("http://例え.jp/a/b?q")?
let i = iri.resolve(base, iri.parse("../c#d")?)?
"$i" // => "http://例え.jp/c#d"
i.host() // => .Some("例え.jp")
"${iri.normalize(iri.parse("HTTP://A.com/%7Eb/./c")?)}" // => "http://a.com/~b/c"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 500 addresses, normalized | `iri-string` 0.7.16 | 0.95 |
<!-- /speed -->

## Differences from the crate

There are no URI Templates (RFC 6570). ASCII letters are lowercased even in a host that has other characters. For the addresses of web pages use `std.url`, which follows the WHATWG rules.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
