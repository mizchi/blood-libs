# ego_tree

A tree whose nodes are in one vector and are named by number, so any of them can be reached, moved and linked in constant time.

A port of the Rust crate [`ego-tree`](https://crates.io/crates/ego-tree) 0.11.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ego_tree-v0.1.0 --path pkgs/ego_tree
```

```blood
let t: ego_tree.Tree<str> = ego_tree.Tree.new("html")
let body = t.append(t.root(), "body")
let list = t.append(body, "ul")
let item = t.append(list, "li")
let _ = t.insert_before(list, "h1")
t.append_id(body, item)
"$t" // => "html\n└── body\n    ├── h1\n    ├── ul\n    └── li\n"
```

## Differences from the crate

- Every function belongs to the tree and takes a `NodeId`. The crate hands out references to nodes. An id is only valid for the tree that gave it.
- `reparent_from_id_append` and `reparent_from_id_prepend` of 0.11.1 leave the old parent in all children but the first and the last. The port gives every child its new parent.
- `for_each_child`, `for_each_ancestor`, `for_each_descendant` and `traverse` call a closure. Siblings are reached with `next_sibling` and `prev_sibling`.
- There is no `tree!` macro and no `clone_subtree`.

## Licence

ISC. The copyright notice of the original is in [LICENSE](LICENSE).
