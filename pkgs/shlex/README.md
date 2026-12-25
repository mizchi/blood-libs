# shlex

Splits text into words by the rules of the shell, and quotes words.

A port of the Rust crate [`shlex`](https://crates.io/crates/shlex) 2.0.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@shlex-v0.1.0 --path pkgs/shlex
```

```blood
shlex.split("cp 'my file' b\\ c # note")? // => ["cp", "my file", "b c"]
shlex.join(["echo", "it's"])? // => "echo \"it's\""
```

## Differences from the crate

A `\` followed by a newline at the start of a word leaves nothing behind, as in the shell (the crate makes an empty word). Errors carry the line number.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
