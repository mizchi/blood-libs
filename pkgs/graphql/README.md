# graphql

Reads and writes GraphQL queries and schemas.

A port of the Rust crate [`graphql-parser`](https://crates.io/crates/graphql-parser) 0.4.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@graphql-v0.1.0 --path pkgs/graphql
```

```blood
let document = graphql.parse("query Q($$id: ID!) { user(id: $$id) { name } }")?
graphql.print(document) // => "query Q($$id: ID!) {\n  user(id: $$id) {\n    name\n  }\n}\n"
graphql.minify("{ user { name, age } }")? // => "{user{name age}}"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 3.01 |
| `print` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 0.47 |
<!-- /speed -->

## Differences from the crate

Numbers keep the spelling they had. Reads forms that are in the specification but that the crate does not read (`extend schema`, directives on variables and so on), and refuses a fragment named `on`. Nesting goes up to 100 levels.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
