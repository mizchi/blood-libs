# unescaper

Turns `\n`, `\x41`, `\u{1f600}`, `\101` and the like back into the characters they stand for.

A port of the Rust crate [`unescaper`](https://crates.io/crates/unescaper) 0.2.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@unescaper-v0.1.0 --path pkgs/unescaper
```

```blood
unescaper.unescape(r#"\x41\u3042\t"#)? // => "Aあ\t"
unescaper.unescape_lossy(r#"\q\n"#) // => "\\q\n"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `unescape` | 64 KiB with an escape in most sentences | `unescaper` 0.2.0 | 4.12 |
<!-- /speed -->

## Differences from the crate

The position of an error is the byte position of the `\`. Digits with a sign, as in `\x+1`, are refused. `unescape_lossy` leaves only the `\` it cannot read and goes on.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
