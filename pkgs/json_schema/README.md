# json_schema

Checks a JSON value against the rules of a JSON Schema (draft 2020-12) and returns where rules are broken.

A port of the Rust crate [`jsonschema`](https://crates.io/crates/jsonschema) 0.46.10. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@json_schema-v0.1.0 --path pkgs/json_schema
```

```blood
let rules = std.json.Value.parse("{\"properties\": {\"年\": {\"type\": \"integer\", \"minimum\": 0}}, \"required\": [\"名\"]}")?
let schema = json_schema.compile(rules)?
schema.accepts(std.json.Value.parse("{\"名\": \"花\", \"年\": 3}")?)? // => true
let found = schema.check(std.json.Value.parse("{\"年\": -1}")?)?
found[0].missing // => .Some("名")
"${found[1].value} ${found[1].rule}" // => "/年 /properties/年/minimum"
```

## Differences from the crate

Reads only draft 2020-12, and a reference out of the document is an error. `format` and `content…` are not checked (nor does the crate by default for 2020-12).
`compile` finds broken references even in `$defs` that are not used. The place of a rule is always given from the root of the document.
A property that is not allowed counts as one problem for each such value, not one for the whole object. For rules whose references go round without moving on in the value, it returns `Loop` instead of an answer.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
