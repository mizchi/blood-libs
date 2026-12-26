# ucd

General category, script, and whether a character can be part of an identifier.

A port of the Rust crates [`unicode-xid`](https://crates.io/crates/unicode-xid) 0.2.6, [`unicode-properties`](https://crates.io/crates/unicode-properties) 0.1.5 and [`unicode-script`](https://crates.io/crates/unicode-script) 0.5.9. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ucd-v0.1.1 --path pkgs/ucd
```

```blood
ucd.category('あ').code() // => "Lo"
ucd.script('あ').name() // => "Hiragana"
ucd.is_xid_start('_') // => false
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `identifiers` | Which characters of 64 KiB can start or continue a name | `unicode-ident` 1.0.27 | 0.72 |
| `script` | The script of each character in 64 KiB | `unicode-script` 0.5.9 | 4.50 |
<!-- /speed -->

## Licence

MIT and Unicode-3.0. The copyright notices of the originals are in [LICENSE](LICENSE).
