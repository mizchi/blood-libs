# nanoid

Short random identifiers that are safe in URLs.

A port of the Rust crate [`nanoid`](https://crates.io/crates/nanoid) 0.5.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@nanoid-v0.1.0 --path pkgs/nanoid
```

```blood
let r = std.rand.seeded(1) // in real use, take a seed that cannot be guessed
let id = nanoid.generate(21, nanoid.URL, { mut b => for i in 0..b.len() { b[i] = r.below(256).to_u8() } })
id.len() // => 21
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
