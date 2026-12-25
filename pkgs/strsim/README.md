# strsim

How similar two strings are.

A port of the Rust crate [`strsim`](https://crates.io/crates/strsim) 0.11.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@strsim-v0.1.0 --path pkgs/strsim
```

```blood
strsim.levenshtein("kitten", "sitting") // => 3
strsim.osa_distance("ab", "ba") // => 1
strsim.jaro_winkler("cheeseburger", "cheese fries") > 0.86 // => true
```

## Differences from the crate

`sorensen_dice` counts pairs of adjacent characters, not of adjacent bytes.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
