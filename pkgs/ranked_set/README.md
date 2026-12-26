# ranked_set

A sorted set that also knows positions: which item is the thousandth, and how many come before this one.

A port of the Rust crate [`skiplist`](https://crates.io/crates/skiplist) 2.0.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ranked_set-v0.1.0 --path pkgs/ranked_set
```

```blood
let scores: ranked_set.RankedSet<u64> = ranked_set.RankedSet.from_vec([50, 20, 90, 70])
assert scores.get(1) is .Some(50)
scores.rank(80) // => 3
scores.insert(60) // => true
scores.index_of(60) // => .Some(2)
scores.pop_last() // => .Some(90)
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `insert` | Insert 5,000 items, find each by value and by position | `skiplist` 2.0.1 | 2.70 |
<!-- /speed -->

## Differences from the crate

It does what `SkipSet` does, but is not a skip list. The items are in short sorted runs, which lie together in memory, and a second tree counts them. No random numbers are needed. `rank` gives a position also for items that are not in the set. `SkipList`, `SkipMap` and `OrderedSkipList` are not here.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
