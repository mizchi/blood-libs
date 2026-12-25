# tree

Trees drawn with box characters. A node can have several lines.

A port of the Rust crate [`termtree`](https://crates.io/crates/termtree) 1.0.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@tree-v0.1.0 --path pkgs/tree
```

```blood
let src = tree.Tree { text: "src", leaves: [tree.Tree.new("main.rs")] }
let all = tree.Tree { text: "app", leaves: [src, tree.Tree.new("Cargo.toml")] }
"$all" // => "app\n├── src\n│   └── main.rs\n└── Cargo.toml\n"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `show` | 1,000 nodes | `termtree` 1.0.0 | 1.91 |
<!-- /speed -->

## Differences from the crate

The style of the lines cannot be chosen. An empty leaf is drawn as a line too.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
