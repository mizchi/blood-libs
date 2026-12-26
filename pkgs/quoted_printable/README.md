# quoted_printable

An encoding for the bodies of emails.

A port of the Rust crate [`quoted_printable`](https://crates.io/crates/quoted_printable) 0.5.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@quoted_printable-v0.1.1 --path pkgs/quoted_printable
```

```blood
quoted_printable.encode("café = 1") // => "caf=C3=A9 =3D 1"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `decode` | 64 KiB of UTF-8 text, encoded | `quoted_printable` 0.5.2 | 1.78 |
| `encode` | 64 KiB of UTF-8 text | `quoted_printable` 0.5.2 | 1.58 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
