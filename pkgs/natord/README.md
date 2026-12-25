# natord

Compares the numbers inside names by value. `img2` comes before `img10`.

A port of the Rust crate [`natord`](https://crates.io/crates/natord) 1.0.9. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@natord-v0.1.0 --path pkgs/natord
```

```blood
let files: Vec<str> = ["img12.png", "img10.png", "IMG3.png", "img2.png"]
files.sort_by { (a: str, b: str) -> Ordering => natord.compare(a, b, true) }
files // => ["img2.png", "IMG3.png", "img10.png", "img12.png"]
```

## Differences from the crate

Ignoring case uses the one-to-one mapping of characters (only `İ` can come out differently).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
