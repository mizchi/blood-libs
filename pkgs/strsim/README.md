# strsim

How similar two strings are.

A port of the Rust crate [`strsim`](https://crates.io/crates/strsim) 0.11.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@strsim-v0.1.1 --path pkgs/strsim
```

```blood
strsim.levenshtein("kitten", "sitting") // => 3
strsim.osa_distance("ab", "ba") // => 1
strsim.jaro_winkler("cheeseburger", "cheese fries") > 0.86 // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `damerau` | Damerau-Levenshtein, 200 pairs of names | `strsim` 0.11.1 | 1.27 |
| `jaro_winkler` | 200 pairs of names | `strsim` 0.11.1 | 1.83 |
| `levenshtein` | 200 pairs of names | `strsim` 0.11.1 | 1.68 |
<!-- /speed -->

## Differences from the crate

`sorensen_dice` counts pairs of adjacent characters, not of adjacent bytes.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
