# inflector

English plurals, singulars and ordinals, and the names of tables, classes and foreign keys. Styles such as snake_case are in `heck`.

A port of the Rust crate [`Inflector`](https://crates.io/crates/Inflector) 0.11.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@inflector-v0.1.0 --path pkgs/inflector
```

```blood
inflector.plural("category") // => "categories"
inflector.singular("matrices") // => "matrix"
inflector.table_case("LineItem") // => "line_items"
inflector.foreign_key("shop::LineItem") // => "line_item_id"
inflector.ordinal(22) // => "22nd"
```

## Differences from the crate

Singulars in the crate are broken by mistakes in copying the rules (heroes → her, wolves → wof, data → daum). The plural of mouse also becomes mouseice.
Here the original rules of Rails are followed. Only the last word changes, and capitals are kept.

## Licence

BSD-2-Clause. The copyright notice of the original is in [LICENSE](LICENSE).
