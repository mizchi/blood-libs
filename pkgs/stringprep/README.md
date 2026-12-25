# stringprep

Normalizes names and passwords for authentication and XMPP.

A port of the Rust crate [`stringprep`](https://crates.io/crates/stringprep) 0.1.5. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@stringprep-v0.1.0 --path pkgs/stringprep
```

```blood
stringprep.saslprep("I\u{ad}X")? // => "IX"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
