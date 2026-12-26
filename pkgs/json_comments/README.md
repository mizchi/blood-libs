# json_comments

Blanks out comments and trailing commas in the JSON of configuration files. The positions of the characters do not change.

A port of the Rust crate [`json-strip-comments`](https://crates.io/crates/json-strip-comments) 3.1.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@json_comments-v0.1.1 --path pkgs/json_comments
```

```blood
json_comments.strip("{\"b\": [1, 2,], /* two */ }")? // => "{\"b\": [1, 2 ]            }"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `strip` | 90 KiB with comments | `json-strip-comments` 3.1.3 | 2.27 |
<!-- /speed -->

## Differences from the crate

Newlines inside `/* */` are kept (the crate makes them spaces, which shifts line numbers). A comma without a value, as in `[,]`, is not removed. An unclosed string or comment is always an error.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
