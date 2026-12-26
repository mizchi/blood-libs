# persistent

Maps and lists that never change: a change gives a new version, and all older versions stay as they were. Versions share what they have in common.

A port of the Rust crate [`rpds`](https://crates.io/crates/rpds) 1.2.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@persistent-v0.1.0 --path pkgs/persistent
```

```blood
let all: persistent.Maps<str, u64> = persistent.Maps.new()
let first = all.insert(all.empty(), "tea", 3)
let second = all.insert(first, "tea", 5)
assert all.get(first, "tea") is .Some(3)
assert all.get(second, "tea") is .Some(5)
all.len(all.remove(second, "tea")) // => 0
```

`SortedMaps` keeps the order of the keys, and `Vectors` is a list:

```blood
let lists: persistent.Vectors<u64> = persistent.Vectors.new()
let a = lists.extend(lists.empty(), [1, 2, 3])
let b = lists.set(a, 0, 9)
assert lists.get(a, 0) is .Some(1)
assert lists.get(b, 0) is .Some(9)
let kept = lists.keep([b])
lists.len(kept[0]) // => 3
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `map` | Insert 5,000 entries keeping every version, read them from the last | `rpds` 1.2.1 | 5.06 |
| `sorted` | Insert 5,000 entries in order of keys, keeping every version | `rpds` 1.2.1 | 5.38 |
| `vector` | Push 5,000 items and change each, keeping every version | `rpds` 1.2.1 | 11.08 |
<!-- /speed -->

## Differences from the crate

A version is a small value that can be copied. The contents of all versions are in one `Maps`, `SortedMaps` or `Vectors`, which every call gets. Nothing is counted or freed on the way, which makes changes quicker, but memory only comes back through `keep`: it takes the versions that are still needed and drops what the others used.

`Maps` stands for `HashTrieMap`, `SortedMaps` for `RedBlackTreeMap`, and `Vectors` for `Vector`. `List`, `Stack` and `Queue` have no type of their own: `Vectors` adds and drops at the end (`push`, `drop_last`) and drops at the front (`drop_first`). For a set, take `()` as the value.

New are `rank`, `key_at`, `value_at` and `for_range`, which find entries by position in `SortedMaps`. That one is a tree balanced by size, not a red-black tree.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
