# unescaper

Turns `\n`, `\x41`, `\u{1f600}`, `\101` and the like back into the characters they stand for.

A port of the Rust crate [`unescaper`](https://crates.io/crates/unescaper) 0.2.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@unescaper-v0.1.0 --path pkgs/unescaper
```

```blood
unescaper.unescape(r#"\x41\u3042\t"#)? // => "Aあ\t"
unescaper.unescape_lossy(r#"\q\n"#) // => "\\q\n"
```

## Differences from the crate

The position of an error is the byte position of the `\`. Digits with a sign, as in `\x+1`, are refused. `unescape_lossy` leaves only the `\` it cannot read and goes on.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
