# ucd

General category, script, and whether a character can be part of an identifier.

A port of the Rust crates [`unicode-xid`](https://crates.io/crates/unicode-xid) 0.2.6, [`unicode-properties`](https://crates.io/crates/unicode-properties) 0.1.5 and [`unicode-script`](https://crates.io/crates/unicode-script) 0.5.9. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ucd-v0.1.0 --path pkgs/ucd
```

```blood
ucd.category('あ').code() // => "Lo"
ucd.script('あ').name() // => "Hiragana"
ucd.is_xid_start('_') // => false
```

## Licence

MIT and Unicode-3.0. The copyright notices of the originals are in [LICENSE](LICENSE).
