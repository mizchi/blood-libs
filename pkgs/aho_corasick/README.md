# aho_corasick

Finds many words in a text in one pass, however many words there are. The words are kept in a compact table that can be written out and read back.

A port of the Rust crate [`daachorse`](https://crates.io/crates/daachorse) 5.1.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@aho_corasick-v0.1.0 --path pkgs/aho_corasick
```

```blood
let f = aho_corasick.Finder.of(["he", "she", "hers"], .LeftmostLongest)
let text = "ushers and hens"
assert [text[m.start..m.end].clone() for m in f.matches(text)] == ["she", "he"]
// Word by word in Japanese, one character is one step.
let g = aho_corasick.CharFinder.of(["東京", "東京都", "京都"], .LeftmostLongest)
[m.value for m in g.matches("東京都と京都")] // => [1, 2]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Build a finder for 4,000 paths | `daachorse` 5.1.0 | 1.11 |
| `chars` | Find 500 words in 100 KB of Japanese | `daachorse` 5.1.0 | 0.79 |
| `find` | Find 500 words in 100 KB of English | `daachorse` 5.1.0 | 0.84 |
| `rare` | Find 20 rare words in 100 KB of English | `daachorse` 5.1.0 | 1.26 |
<!-- /speed -->

## Differences from the crate

- The bytes are the same as those of the crate for values of `u32`, the only type of value here. `Finder` is `DoubleArrayAhoCorasick`, and `CharFinder` is `CharwiseDoubleArrayAhoCorasick`.
- `find` follows the kind that was given to `build`. In the crate, `find_iter` and `leftmost_find_iter` panic for the other kinds.
- With an empty word among the leftmost ones, 5.1.0 returns the same place for ever when the text ends inside a word, and `CharwiseDoubleArrayAhoCorasick` can return a place inside a character. The port does neither.
- `from_bytes` also refuses tables in which a search would never end.
- `Stream` takes a text in pieces, in place of the iterators over bytes and the steppers.
- There is no `corpus`, which orders the table by a sample of the texts, and no `cache_depths`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
