# terminfo

Reads the table of what a terminal can do (compiled terminfo), and fills in the control strings for moving the cursor, setting colours and so on.

A port of the Rust crate [`terminfo`](https://crates.io/crates/terminfo) 0.9.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@terminfo-v0.1.0 --path pkgs/terminfo
```

```blood
// setaf chooses between 8, 16 and 256 colours by the number.
let setaf = "\x1b[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m"
std.bytes.to_str(terminfo.expand(setaf, [.Number(12)])?)? // => "\x1b[94m"
let missing = (try terminfo.parse(b"not an entry")) is .Err(.Magic) // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `expand` | Move the cursor 200 times, set 200 colours | `terminfo` 0.9.0 | 0.89 |
| `parse` | One entry with 133 strings | `terminfo` 0.9.0 | 2.68 |
<!-- /speed -->

## Differences from the crate

Capabilities are looked up by their short names, such as `colors` and `cup`. Formatting is the same as in ncurses (in the crate `%!` is inverted, nested conditionals go wrong, `%3d` pads with zeros, and an unknown command loops forever). Broken offsets are an error, not a panic. There is no searching through environment variables and the disk, and no reading of the source form for `tic`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
