# otp

The 6-digit codes of authenticator apps (HOTP and TOTP).

A port of the Rust crate [`totp-rs`](https://crates.io/crates/totp-rs) 6.0.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@otp-v0.1.0 --path pkgs/otp
```

```blood
let t = otp.Totp { secret: b"12345678901234567890".to_vec() }
t.code(1000) // => otp.hotp(b"12345678901234567890", 33)
t.check(t.code(1000), 1040) // => .Some(33)
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `totp` | 500 codes with SHA-1 | `totp-rs` 6.0.0 | 1.35 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
