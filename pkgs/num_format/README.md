# num_format

Digit grouping for 542 locales.

A port of the Rust crate [`num-format`](https://crates.io/crates/num-format) 0.4.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@num_format-v0.1.0 --path pkgs/num_format
```

```blood
num_format.integer(-1234567) // => "-1,234,567"
let german = num_format.locale("de") ?? num_format.Style {}
num_format.format("1234567.5", german)? // => "1.234.567,5"
```

## Differences from the crate

The crate takes only integers. `format` here takes any number of digits, and numbers with a fraction too.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
