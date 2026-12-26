# wildmatch

Matching with only `*` and `?`. The symbols can be chosen. Matching of paths is in the glob of `pkg/walk`, so this looks at the whole text.

A port of the Rust crate [`wildmatch`](https://crates.io/crates/wildmatch) 2.7.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@wildmatch-v0.1.1 --path pkgs/wildmatch
```

```blood
wildmatch.matches("*.t?t", "notes.txt") // => true
wildmatch.matches("ÉTÉ%_", "été 24", true, '%', '_') // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `matches` | Two patterns against 1,000 names | `wildmatch` 2.7.0 | 1.12 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
