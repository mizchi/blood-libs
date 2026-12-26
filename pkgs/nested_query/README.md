# nested_query

Converts between nested query strings such as `a[b][]=1` and `std.json.Value`.

A port of the Rust crate [`serde_qs`](https://crates.io/crates/serde_qs) 1.1.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@nested_query-v0.1.1 --path pkgs/nested_query
```

```blood
let v = nested_query.parse("user[name]=Ann+B&user[tags][]=x&user[tags][]=y")?
std.json.encode(v) // => "{\"user\":{\"name\":\"Ann B\",\"tags\":[\"x\",\"y\"]}}"
nested_query.to_str(v)? // => "user[name]=Ann+B&user[tags][0]=x&user[tags][1]=y"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 200 queries | `serde_qs` 1.1.3 | 1.38 |
<!-- /speed -->

## Differences from the crate

Keys are in the order they first came (the crate does the same if you choose `indexmap`). Numbers that do not run on from 0 become names in an `object` (an error in the crate). `007` is not the same as 7: it stays as a name. A broken `%` is kept as a character.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
