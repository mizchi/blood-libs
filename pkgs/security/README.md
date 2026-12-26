# security

Finds identifiers that cannot be told apart by eye (UTS #39).

A port of the Rust crate [`unicode-security`](https://crates.io/crates/unicode-security) 0.1.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@security-v0.1.1 --path pkgs/security
```

```blood
security.looks_like("pаypal", "paypal") // => true
security.scripts("pаypal").is_mixed() // => true
security.level("Tokyo東京") // => .HighlyRestrictive
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `level` | 500 names | `unicode-security` 0.1.3 | 1.00 |
| `skeleton` | 32 KiB in many scripts | `unicode-security` 0.1.3 | 1.54 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
