# rangemap

Maps and sets keyed by ranges. Adjacent ranges with the same value join, and a new range cuts into the old ones.

A port of the Rust crate [`rangemap`](https://crates.io/crates/rangemap) 1.10.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@rangemap-v0.1.0 --path pkgs/rangemap
```

```blood
let m: rangemap.RangeMap<u64, str> = rangemap.RangeMap.new()
m.insert(0, 10, "low")
m.insert(4, 6, "high")
[(s.start, s.end) for s in m.spans()] // => [(0, 4), (4, 6), (6, 10)]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `insert` | Insert 2,000 ranges, look up 2,000 keys | `rangemap` 1.10.0 | 0.85 |
<!-- /speed -->

## Differences from the crate

An empty range is ignored instead of causing a panic. The union of sets also joins ranges that only touch (`union` in the Rust version does not).

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
