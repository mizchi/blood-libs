# rope

A string suited to editing long documents. Inserting, deleting, cutting and pasting are fast, and so is converting between positions in characters, bytes, UTF-16 and lines.

A port of the Rust crate [`ropey`](https://crates.io/crates/ropey) 1.6.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@rope-v0.1.0 --path pkgs/rope
```

```blood
let r = rope.Rope.new("one\ntwo\nthree")
r.replace(0, 3, "zero")?
r.line(0)? // => "zero\n"
r.convert(2, .Line, .Char)? // => 9
r.slice(5, 8)? // => "two"
```

## Differences from the crate

All position conversions are in one function, `convert`. Parts are returned as `str`; there is no borrowed `RopeSlice`. Cloning copies the whole text.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
