# zerotrie

A map from texts to numbers in one small run of bytes. Reading needs no decoding and no allocation, so the bytes can come straight from a file or a constant.

A port of the Rust crate [`zerotrie`](https://crates.io/crates/zerotrie) 0.2.5. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@zerotrie-v0.1.0 --path pkgs/zerotrie
```

```blood
let t = zerotrie.ZeroTrie.build([("en", 1), ("en-GB", 2), ("eo", 30), ("ja", 400)])?
assert t.get("en-GB") is .Some(2) && t.get("e") is .None
// `get` also takes bytes that are not owned.
zerotrie.get(t.view_of(), "ja", .PerfectHash) // => .Some(400)
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Build a trie of 4,000 paths | `zerotrie` 0.2.5 | 3.04 |
| `get` | Look up 4,000 paths | `zerotrie` 0.2.5 | 0.90 |
<!-- /speed -->

## Differences from the crate

- The bytes are the same as those of the crate for each of the four kinds. `Kind` takes the place of the four types `ZeroAsciiIgnoreCaseTrie`, `ZeroTrieSimpleAscii`, `ZeroTriePerfectHash` and `ZeroTrieExtendedCapacity`.
- `build` takes the keys in any order.
- For some keys with mixed case, `ZeroAsciiIgnoreCaseTrie` of 0.2.5 panics. The port fails with `.MixedCase` for all of them.
- There is no builder for constants. Build the trie once, keep its bytes in a file, and read them with `embed` or from disk.

## Licence

MIT and Unicode-3.0. The copyright notice of the original is in [LICENSE](LICENSE).
