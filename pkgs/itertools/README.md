# itertools

Adjacent items, combinations, permutations and handling of duplicates.

A port of the Rust crate [`itertools`](https://crates.io/crates/itertools) 0.14.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@itertools-v0.1.0 --path pkgs/itertools
```

```blood
let xs: Vec<u64> = [1, 2, 3]
let sums: Vec<u64> = []
itertools.each_combination(xs, 2) { c => sums.push(c[0] + c[1]) }
sums // => [3, 4, 5]
itertools.unique([3u64, 1, 3, 2, 1]) // => [3, 1, 2]
itertools.run_lengths([7u64, 7, 9]) // => [(2, 7), (1, 9)]
```

## Differences from the crate

Works on slices and closures instead of iterators. The closure borrows one buffer that is reused, so nothing is allocated per combination.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
