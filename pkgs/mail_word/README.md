# mail_word

Puts Japanese and other non-ASCII text into email headers (RFC 2047).

A port of the Rust crate [`email-encoding`](https://crates.io/crates/email-encoding) 0.4.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@mail_word-v0.1.1 --path pkgs/mail_word
```

```blood
let word = mail_word.encode("日本語")
mail_word.decode(word) // => "日本語"
mail_word.encode("plain") // => "plain"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `encode` | 500 subjects in many scripts | `email-encoding` 0.4.4 | 1.10 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
