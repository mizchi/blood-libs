# shellexpand

Expands `~`, `$NAME` and `${NAME:-default}`. The environment is passed as a function.

A port of the Rust crate [`shellexpand`](https://crates.io/crates/shellexpand) 3.1.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@shellexpand-v0.1.0 --path pkgs/shellexpand
```

```blood
let home: Option<str> = .Some("/home/mio")
shellexpand.expand("~/work/$$USER/$${EDITOR:-vi}", home, { name => if name == "USER" { .Some("mio") } else { .None } })? // => "/home/mio/work/mio/vi"
shellexpand.tilde("~/x", home) // => "/home/mio/x"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `expand` | 500 paths | `shellexpand` 3.1.2 | 1.08 |
<!-- /speed -->

## Differences from the crate

`:-` uses the default also when the variable is empty, and `~$X` is not expanded (both as in POSIX).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
