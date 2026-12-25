# stemmer

Strips the endings of words so that a search can group them (Snowball). English, French, German, Spanish, Italian, Portuguese, Russian, Danish, Norwegian and Swedish.

A port of the Rust crate [`rust-stemmers`](https://crates.io/crates/rust-stemmers) 1.2.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@stemmer-v0.1.1 --path pkgs/stemmer
```

```blood
[stemmer.stem(w, .English) for w in ["connect", "connected", "connections"]] // => ["connect", "connect", "connect"]
stemmer.stem("häuser", .German) // => "haus"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `english` | 5,000 words | `rust-stemmers` 1.2.0 | 1.32 |
<!-- /speed -->

## Differences from the crate

The input has to be lowercase. Arabic, Dutch, Finnish, Greek, Hungarian, Romanian, Tamil and Turkish are not there.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
