# shellexpand

Expands `~`, `$NAME` and `${NAME:-default}`. The environment is passed as a function.

A port of the Rust crate [`shellexpand`](https://crates.io/crates/shellexpand) 3.1.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@shellexpand-v0.1.0 --path pkgs/shellexpand
```

```blood
let home: Option<str> = .Some("/home/mio")
shellexpand.expand("~/work/$$USER/$${EDITOR:-vi}", home, { name => if name == "USER" { .Some("mio") } else { .None } })? // => "/home/mio/work/mio/vi"
shellexpand.tilde("~/x", home) // => "/home/mio/x"
```

## Differences from the crate

`:-` uses the default also when the variable is empty, and `~$X` is not expanded (both as in POSIX).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
