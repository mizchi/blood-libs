# security

Finds identifiers that cannot be told apart by eye (UTS #39).

A port of the Rust crate [`unicode-security`](https://crates.io/crates/unicode-security) 0.1.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@security-v0.1.0 --path pkgs/security
```

```blood
security.looks_like("pаypal", "paypal") // => true
security.scripts("pаypal").is_mixed() // => true
security.level("Tokyo東京") // => .HighlyRestrictive
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
