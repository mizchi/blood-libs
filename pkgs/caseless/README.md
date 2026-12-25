# caseless

Compares while ignoring case, as Unicode defines it. `std.text.eq_fold` only looks at characters that map one to one.

A port of the Rust crate [`caseless`](https://crates.io/crates/caseless) 0.2.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@caseless-v0.1.0 --path pkgs/caseless
```

```blood
caseless.matches("Straße", "STRASSE") // => true
caseless.canonical_matches("É", "e\u{301}") // => true
caseless.compatibility_matches("㎒ ﬁ", "mhz FI") // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `compatibility` | Compare 8 KiB with its upper case | `caseless` 0.2.2 | 1.20 |
| `fold` | 64 KiB in many scripts | `caseless` 0.2.2 | 1.23 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
