# terminfo

Reads the table of what a terminal can do (compiled terminfo), and fills in the control strings for moving the cursor, setting colours and so on.

A port of the Rust crate [`terminfo`](https://crates.io/crates/terminfo) 0.9.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@terminfo-v0.1.0 --path pkgs/terminfo
```

```blood
// setaf chooses between 8, 16 and 256 colours by the number.
let setaf = "\x1b[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m"
std.bytes.to_str(terminfo.expand(setaf, [.Number(12)])?)? // => "\x1b[94m"
let missing = (try terminfo.parse(b"not an entry")) is .Err(.Magic) // => true
```

## Differences from the crate

Capabilities are looked up by their short names, such as `colors` and `cup`. Formatting is the same as in ncurses (in the crate `%!` is inverted, nested conditionals go wrong, `%3d` pads with zeros, and an unknown command loops forever). Broken offsets are an error, not a panic. There is no searching through environment variables and the disk, and no reading of the source form for `tic`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
