# jsonpath

Picks values, or where they are, out of JSON with JSONPath (RFC 9535).

A port of the Rust crate [`jsonpath-rust`](https://crates.io/crates/jsonpath-rust) 1.0.13. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@jsonpath-v0.1.1 --path pkgs/jsonpath
```

```blood
let shop = std.json.Value.parse("{\"items\": [{\"name\": \"茶\", \"price\": 300}, {\"name\": \"菓子\", \"price\": 900}]}")?
let cheap = jsonpath.parse("$.items[?@.price < 500].name")?
let names = cheap.query(shop)?
names[0].as_str() // => .Some("茶")
cheap.locate(shop)? // => ["$['items'][0]['name']"]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `query` | Three queries on 300 records | `jsonpath-rust` 1.0.13 | 6.18 |
<!-- /speed -->

## Differences from the crate

It only selects: there is no changing or deleting. Where the crate departs from the RFC, the RFC is followed: `count` of an empty list is 0, and `[a, b]` lists its results value by value, for example. The functions the crate adds, such as `in` and `any_of`, are not there.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
