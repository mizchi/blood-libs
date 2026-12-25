# otp

The 6-digit codes of authenticator apps (HOTP and TOTP).

A port of the Rust crate [`totp-rs`](https://crates.io/crates/totp-rs) 6.0.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@otp-v0.1.0 --path pkgs/otp
```

```blood
let t = otp.Totp { secret: b"12345678901234567890".to_vec() }
t.code(1000) // => otp.hotp(b"12345678901234567890", 33)
t.check(t.code(1000), 1040) // => .Some(33)
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
