# mail_word

Puts Japanese and other non-ASCII text into email headers (RFC 2047).

A port of the Rust crate [`email-encoding`](https://crates.io/crates/email-encoding) 0.4.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@mail_word-v0.1.0 --path pkgs/mail_word
```

```blood
let word = mail_word.encode("日本語")
mail_word.decode(word) // => "日本語"
mail_word.encode("plain") // => "plain"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
