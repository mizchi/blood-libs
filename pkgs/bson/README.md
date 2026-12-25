# bson

The documents of MongoDB. Reads and writes every type, including those no longer in use.

A port of the Rust crate [`bson`](https://crates.io/crates/bson) 3.1.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bson-v0.1.0 --path pkgs/bson
```

```blood
let doc = bson.Document { entries: [("n", .Int32 { value: 7 }), ("tags", .List { items: [.Str { value: "a" }] })] }
let back = bson.decode(bson.encode(doc)?)?
back.get("n") is .Some(.Int32 { value: 7 }) // => true
```

## Differences from the crate

When a key appears twice, both are kept. A Decimal128 is passed as its 16 bytes (it is not turned into a decimal string). Nesting goes up to 128 levels. There is no Extended JSON.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
