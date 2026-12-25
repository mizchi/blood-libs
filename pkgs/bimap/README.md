# bimap

A one-to-one table that can be looked up by the value on either side.

A port of the Rust crate [`bimap`](https://crates.io/crates/bimap) 0.6.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@bimap-v0.1.0 --path pkgs/bimap
```

```blood
let ports: bimap.BiMap<str, u64> = bimap.BiMap.new()
let _ = ports.insert("https", 443)
assert ports.right_of("https") is .Some(443)
assert ports.left_of(443) is .Some("https")
```

## Differences from the crate

Only the version based on hashing. `Replaced`, which corresponds to `Overwritten`, returns only the values that were removed.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
