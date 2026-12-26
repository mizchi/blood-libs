# json_patch

- `json-patch`: Makes and applies JSON patches (RFC 6902, and Merge Patch, RFC 7396).
- `jsonptr`: Points at places inside JSON in the form `/a/0/b` (RFC 6901).

Ports of the Rust crates [`json-patch`](https://crates.io/crates/json-patch) 4.2.0 and [`jsonptr`](https://crates.io/crates/jsonptr) 0.7.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@json_patch-v0.1.1 --path pkgs/json_patch
```

## json-patch

```blood
let (a, b) = (std.json.decode<std.json.Value>("{\"k\": [1, 2]}")?, std.json.decode<std.json.Value>("{\"k\": [1, 9, 2]}")?)
let patch = json_patch.diff(a, b)
"${json_patch.to_value(patch)}" // => "[{\"op\":\"add\",\"path\":\"/k/1\",\"value\":9}]"
json_patch.apply(a, patch)? // => b
```

Differences: `test` compares numbers by value, so `1` and `1.0` are equal (as the RFC says). After a failure the document is as it was before. The crate can panic while rolling back.

## jsonptr

```blood
let doc = std.json.decode<std.json.Value>("{\"a\": [1, {\"b/c\": 2}]}")?
"${json_patch.find(doc, "/a/1/b~1c")? ?? .Null}" // => "2"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `apply` | 600 changes to 200 records | `json-patch` 4.2.0 | 1.32 |
| `merge` | One object of 200 members onto another | `json-patch` 4.2.0 | 1.16 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
