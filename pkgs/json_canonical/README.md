# json_canonical

The canonical form of RFC 8785. Equal values give equal bytes, so it can be signed or hashed.

A port of the Rust crate [`serde_json_canonicalizer`](https://crates.io/crates/serde_json_canonicalizer) 0.4.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@json_canonical-v0.1.1 --path pkgs/json_canonical
```

```blood
let v = std.json.Value.parse("{\"b\": 1.0, \"a\": 1E30}")?
json_canonical.to_str(v)? // => "{\"a\":1e+30,\"b\":1}"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `print` | 300 records | `serde_json_canonicalizer` 0.4.1 | 4.50 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
