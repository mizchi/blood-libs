# itertools

Adjacent items, combinations, permutations and handling of duplicates.

A port of the Rust crate [`itertools`](https://crates.io/crates/itertools) 0.14.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@itertools-v0.1.1 --path pkgs/itertools
```

```blood
let xs: Vec<u64> = [1, 2, 3]
let sums: Vec<u64> = []
itertools.each_combination(xs, 2) { c => sums.push(c[0] + c[1]) }
sums // => [3, 4, 5]
itertools.unique([3u64, 1, 3, 2, 1]) // => [3, 1, 2]
itertools.run_lengths([7u64, 7, 9]) // => [(2, 7), (1, 9)]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `combinations` | 4 out of 24 items, 10,626 combinations | `itertools` 0.14.0 | 4.09 |
| `kmerge` | Merge 64 sorted lists of 128 numbers | `itertools` 0.14.0 | 1.01 |
| `unique` | Unique values of 10,000 numbers | `itertools` 0.14.0 | 1.71 |
<!-- /speed -->

## Differences from the crate

Works on slices and closures instead of iterators. The closure borrows one buffer that is reused, so nothing is allocated per combination.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
