# structured_fields

The syntax that newer HTTP headers share (RFC 9651). Reads and writes items, lists and dictionaries.

A port of the Rust crate [`sfv`](https://crates.io/crates/sfv) 0.17.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@structured_fields-v0.1.0 --path pkgs/structured_fields
```

```blood
let priority = structured_fields.parse_dictionary("u=2, i;q=0.50")?
priority[0].1 is .One { item } && item.value is .Integer { value: 2 } // => true
structured_fields.dictionary_to_str(priority)? // => "u=2, i;q=0.5"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
