# shlex

Splits text into words by the rules of the shell, and quotes words.

A port of the Rust crate [`shlex`](https://crates.io/crates/shlex) 2.0.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@shlex-v0.1.1 --path pkgs/shlex
```

```blood
shlex.split("cp 'my file' b\\ c # note")? // => ["cp", "my file", "b c"]
shlex.join(["echo", "it's"])? // => "echo \"it's\""
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `join` | Quote and join 1,000 words | `shlex` 1.3.0 | 2.28 |
| `split` | Split 1,000 quoted words | `shlex` 1.3.0 | 1.98 |
<!-- /speed -->

## Differences from the crate

A `\` followed by a newline at the start of a word leaves nothing behind, as in the shell (the crate makes an empty word). Errors carry the line number.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
