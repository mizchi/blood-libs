# ulid

128-bit identifiers that sort by time.

A port of the Rust crate [`ulid`](https://crates.io/crates/ulid) 3.0.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ulid-v0.1.0 --path pkgs/ulid
```

```blood
let id = ulid.Ulid.new(1700000000000, (1, 2))
ulid.parse(id.to_str())?.millis() // => 1700000000000
```

## Differences from the crate

Refuses strings that exceed 128 bits.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
