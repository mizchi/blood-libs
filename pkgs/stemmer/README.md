# stemmer

Strips the endings of words so that a search can group them (Snowball). English, French, German, Spanish, Italian, Portuguese, Russian, Danish, Norwegian and Swedish.

A port of the Rust crate [`rust-stemmers`](https://crates.io/crates/rust-stemmers) 1.2.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@stemmer-v0.1.0 --path pkgs/stemmer
```

```blood
[stemmer.stem(w, .English) for w in ["connect", "connected", "connections"]] // => ["connect", "connect", "connect"]
stemmer.stem("häuser", .German) // => "haus"
```

## Differences from the crate

The input has to be lowercase. Arabic, Dutch, Finnish, Greek, Hungarian, Romanian, Tamil and Turkish are not there.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
