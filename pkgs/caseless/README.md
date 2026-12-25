# caseless

Compares while ignoring case, as Unicode defines it. `std.text.eq_fold` only looks at characters that map one to one.

A port of the Rust crate [`caseless`](https://crates.io/crates/caseless) 0.2.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@caseless-v0.1.0 --path pkgs/caseless
```

```blood
caseless.matches("Straße", "STRASSE") // => true
caseless.canonical_matches("É", "e\u{301}") // => true
caseless.compatibility_matches("㎒ ﬁ", "mhz FI") // => true
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
