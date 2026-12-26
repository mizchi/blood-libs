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

## Differences from the crate

It does what `SkipSet` does, but is not a skip list. The items are in short sorted runs, which lie together in memory, and a second tree counts them. No random numbers are needed. `rank` gives a position also for items that are not in the set. `SkipList`, `SkipMap` and `OrderedSkipList` are not here.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
