# tree

Trees drawn with box characters. A node can have several lines.

A port of the Rust crate [`termtree`](https://crates.io/crates/termtree) 1.0.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@tree-v0.1.0 --path pkgs/tree
```

```blood
let src = tree.Tree { text: "src", leaves: [tree.Tree.new("main.rs")] }
let all = tree.Tree { text: "app", leaves: [src, tree.Tree.new("Cargo.toml")] }
"$all" // => "app\n├── src\n│   └── main.rs\n└── Cargo.toml\n"
```

## Differences from the crate

The style of the lines cannot be chosen. An empty leaf is drawn as a line too.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
