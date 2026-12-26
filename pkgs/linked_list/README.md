# linked_list

A doubly linked list. A handle to an item stays valid while others come and go, and moving, adding or removing an item next to a handle takes the same time in a list of any length.

A port of the Rust crate [`dlv-list`](https://crates.io/crates/dlv-list) 0.6.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@linked_list-v0.1.0 --path pkgs/linked_list
```

```blood
let recent: linked_list.LinkedList<str> = linked_list.LinkedList.new()
let a = recent.push_back("a")
let b = recent.push_back("b")
let _ = recent.push_back("c")
recent.move_to_front(b)?
recent.to_vec() // => ["b", "a", "c"]
recent.remove(a) // => .Some("a")
recent.contains(a) // => false
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `move` | Move each of 5,000 items after another, remove half, walk | `dlv-list` 0.6.0 | 0.91 |
<!-- /speed -->

## Differences from the crate

Where an item no longer exists, `insert_after`, `move_after` and the like fail with `Gone`. The crate stops the program there. `move_to_front` and `move_to_back` are new. There is no way to split a list or to move the items of one list into another.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
