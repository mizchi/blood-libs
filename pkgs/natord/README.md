# natord

Compares the numbers inside names by value. `img2` comes before `img10`.

A port of the Rust crate [`natord`](https://crates.io/crates/natord) 1.0.9. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@natord-v0.1.1 --path pkgs/natord
```

```blood
let files: Vec<str> = ["img12.png", "img10.png", "IMG3.png", "img2.png"]
files.sort_by { (a: str, b: str) -> Ordering => natord.compare(a, b, true) }
files // => ["img2.png", "IMG3.png", "img10.png", "img12.png"]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `sort` | Sort 1,000 file names | `natord` 1.0.9 | 1.63 |
<!-- /speed -->

## Differences from the crate

Ignoring case uses the one-to-one mapping of characters (only `İ` can come out differently).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
