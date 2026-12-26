# fst

Sets and maps with sorted keys that share both beginnings and endings, in one run of bytes. A dictionary often takes less room than its keys. It can be searched by range, by prefix or for near matches without unpacking it.

A port of the Rust crate [`fst`](https://crates.io/crates/fst) 0.4.7. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@fst-v0.1.0 --path pkgs/fst
```

```blood
let t = fst.Fst.map([("sunday", 0), ("monday", 1), ("tuesday", 2), ("saturday", 6)])?
assert t.get("monday") is .Some(1)
let near = t.search(fst.Levenshtein.new("sonday", 1)?)
[std.text.from_utf8_lossy(x.0) for x in near.items(t)] // => ["monday", "sunday"]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Build a map of 4,000 paths | `fst` 0.4.7 | 2.53 |
| `fuzzy` | Find 5 words within 2 changes among 4,000 paths | `fst` 0.4.7 | 0.89 |
| `get` | Look up 4,000 paths | `fst` 0.4.7 | 0.72 |
| `stream` | Go through a map of 4,000 paths | `fst` 0.4.7 | 1.11 |
| `union` | Merge three maps of 2,000 paths | `fst` 0.4.7 | 1.18 |
<!-- /speed -->

## Differences from the crate

- The bytes are the same as those of the crate, so either can read what the other wrote. Bytes of the older versions 1 and 2 are refused.
- There is one type, `Fst`, for `raw::Fst`, `Map` and `Set`. `Builder` takes sorted keys, and `Fst.map` and `Fst.set` sort them first.
- An automaton is a type with the trait `Automaton<S>`, where `S` is its state. `StartsWith`, `Either`, `Both` and `Not` are `starts_with`, `union`, `intersection` and `complement`.
- With a word that is not ASCII, `Levenshtein` of 0.4.7 misses keys: a character that starts with the same byte as one in the word is not seen as a change. The port finds them.
- The set operations call a closure for each key. The hits come in the order of the list.
- Broken bytes give wrong answers, never a trap. `verify` checks the checksum.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
