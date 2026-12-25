# json_comments

Blanks out comments and trailing commas in the JSON of configuration files. The positions of the characters do not change.

A port of the Rust crate [`json-strip-comments`](https://crates.io/crates/json-strip-comments) 3.1.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@json_comments-v0.1.0 --path pkgs/json_comments
```

```blood
json_comments.strip("{\"b\": [1, 2,], /* two */ }")? // => "{\"b\": [1, 2 ]            }"
```

## Differences from the crate

Newlines inside `/* */` are kept (the crate makes them spaces, which shifts line numbers). A comma without a value, as in `[,]`, is not removed. An unclosed string or comment is always an error.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
