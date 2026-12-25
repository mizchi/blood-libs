# ron

Reads and writes RON, the notation for Rust data, as a tree of named values.

A port of the Rust crate [`ron`](https://crates.io/crates/ron) 0.12.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ron-v0.1.0 --path pkgs/ron
```

```blood
let v = ron.parse("Scene(name: \"家\", size: (3, 4), color: Some(Red))")?
v.get("size") is .Some(.Tuple { items, .. }) && items[1].as_i64() == .Some(4) // => true
ron.to_str(v) // => "Scene(name:\"家\",size:(3,4),color:Some(Red))"
```

## Differences from the crate

Unlike `Value` in the crate, it keeps the names of structs and enums, the difference between tuples and lists, and the order. Ranges such as `1..5` are not read.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
