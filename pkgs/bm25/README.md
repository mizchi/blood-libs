# bm25

Ranks documents by how well they match the words of a query (Okapi BM25).

A port of the Rust crate [`bm25`](https://crates.io/crates/bm25) 2.3.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bm25-v0.1.0 --path pkgs/bm25
```

```blood
let index = bm25.Index.new()
let _ = index.add("the cat sat on the mat".split(" "))
let short = index.add("the cat slept".split(" "))
let best = index.search(["cat", "slept"])[0]
best.0 // => short
```

## Differences from the crate

Splitting text into words is up to the caller. The average document length is taken from the documents present after each insertion or removal (it can also be fixed). Scores are `f64`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
