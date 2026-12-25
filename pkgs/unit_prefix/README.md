# unit_prefix

Prefixes such as `k` and `Mi`.

A port of the Rust crate [`unit-prefix`](https://crates.io/crates/unit-prefix) 0.5.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@unit_prefix-v0.1.0 --path pkgs/unit_prefix
```

```blood
let s = unit_prefix.binary(1536.0)
s.symbol() // => "Ki"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
