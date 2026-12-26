# stringprep

Normalizes names and passwords for authentication and XMPP.

A port of the Rust crate [`stringprep`](https://crates.io/crates/stringprep) 0.1.5. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@stringprep-v0.1.1 --path pkgs/stringprep
```

```blood
stringprep.saslprep("I\u{ad}X")? // => "IX"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `saslprep` | 1,000 names in many scripts | `stringprep` 0.1.5 | 1.08 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
