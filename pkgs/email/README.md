# email

Validates email addresses and splits them into parts.

A port of the Rust crate [`email_address`](https://crates.io/crates/email_address) 0.2.10. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@email-v0.1.0 --path pkgs/email
```

```blood
let a = email.parse("\"a b\"@Example.com")?
a.domain() // => "example.com"
email.parse_mailbox("Alice <alice@example.com>")?.0 // => "Alice"
```

## Differences from the crate

The domain is lowercased. `uri` escapes characters as RFC 6068 says.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
