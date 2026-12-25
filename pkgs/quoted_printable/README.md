# quoted_printable

An encoding for the bodies of emails.

A port of the Rust crate [`quoted_printable`](https://crates.io/crates/quoted_printable) 0.5.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@quoted_printable-v0.1.0 --path pkgs/quoted_printable
```

```blood
quoted_printable.encode("café = 1") // => "caf=C3=A9 =3D 1"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
