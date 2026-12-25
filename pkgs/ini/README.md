# ini

INI files. Reads quoted values, escapes such as `\n` and continued lines, and writes them so that they read back as the same values.

A port of the Rust crate [`rust-ini`](https://crates.io/crates/rust-ini) 0.21.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ini-v0.1.0 --path pkgs/ini
```

```blood
let file = ini.parse("[server]\nhost = example.org\ntext = \" a \\\n b\"\n")?
file.get("server", "host") // => .Some("example.org")
ini.to_str(file) // => "[server]\nhost=example.org\ntext=\" a  b\"\n"
```

## Differences from the crate

A line without `=`, and extra characters after `]`, are errors (the crate joins such a line with the next into one key). Indented comments are read as comments too. Values with blanks at either end are written in quotes (the crate leaves the quotes out, so they do not read back). `[]` gets the empty name, the same as what comes before the first section.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
