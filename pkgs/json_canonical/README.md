# json_canonical

The canonical form of RFC 8785. Equal values give equal bytes, so it can be signed or hashed.

A port of the Rust crate [`serde_json_canonicalizer`](https://crates.io/crates/serde_json_canonicalizer) 0.4.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@json_canonical-v0.1.0 --path pkgs/json_canonical
```

```blood
let v = std.json.Value.parse("{\"b\": 1.0, \"a\": 1E30}")?
json_canonical.to_str(v)? // => "{\"a\":1e+30,\"b\":1}"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
