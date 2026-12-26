# inflector

English plurals, singulars and ordinals, and the names of tables, classes and foreign keys. Styles such as snake_case are in `heck`.

A port of the Rust crate [`Inflector`](https://crates.io/crates/Inflector) 0.11.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@inflector-v0.1.1 --path pkgs/inflector
```

```blood
inflector.plural("category") // => "categories"
inflector.singular("matrices") // => "matrix"
inflector.table_case("LineItem") // => "line_items"
inflector.foreign_key("shop::LineItem") // => "line_item_id"
inflector.ordinal(22) // => "22nd"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `plural` | 1,000 words | `Inflector` 0.11.4 | 2.62 |
| `table_case` | 1,000 names | `Inflector` 0.11.4 | 2.31 |
<!-- /speed -->

## Differences from the crate

Singulars in the crate are broken by mistakes in copying the rules (heroes → her, wolves → wof, data → daum). The plural of mouse also becomes mouseice.
Here the original rules of Rails are followed. Only the last word changes, and capitals are kept.

## Licence

BSD-2-Clause. The copyright notice of the original is in [LICENSE](LICENSE).
