# email

Validates email addresses and splits them into parts.

A port of the Rust crate [`email_address`](https://crates.io/crates/email_address) 0.2.10. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@email-v0.1.1 --path pkgs/email
```

```blood
let a = email.parse("\"a b\"@Example.com")?
a.domain() // => "example.com"
email.parse_mailbox("Alice <alice@example.com>")?.0 // => "Alice"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 1,000 addresses | `email_address` 0.2.10 | 3.34 |
<!-- /speed -->

## Differences from the crate

The domain is lowercased. `uri` escapes characters as RFC 6068 says.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
