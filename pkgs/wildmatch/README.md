# wildmatch

Matching with only `*` and `?`. The symbols can be chosen. Matching of paths is in the glob of `pkg/walk`, so this looks at the whole text.

A port of the Rust crate [`wildmatch`](https://crates.io/crates/wildmatch) 2.7.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@wildmatch-v0.1.0 --path pkgs/wildmatch
```

```blood
wildmatch.matches("*.t?t", "notes.txt") // => true
wildmatch.matches("ÉTÉ%_", "été 24", true, '%', '_') // => true
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
