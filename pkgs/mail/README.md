# mail

Reads the headers, MIME tree, bodies, dates and address lists of emails.

A port of the Rust crate [`mailparse`](https://crates.io/crates/mailparse) 0.19.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@mail-v0.1.0 --path pkgs/mail
```

```blood
let m = mail.parse("Subject: =?utf-8?B?44GT44KT?=\nContent-Transfer-Encoding: base64\n\nSGk=")?
m.header("subject") // => .Some("こん")
m.text()? // => "Hi"
mail.parse_date("Fri, 21 Nov 1997 09:55:06 -0600")? // => 880127706
```

```blood
let to = mail.parse_addresses("\"B, A\" <a@b.c>, x@y")?
to.len() // => 2
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | Text and an attachment, 100 KiB | `mailparse` 0.19.0 | 0.25 |
<!-- /speed -->

## Differences from the crate

A date that does not exist is an error, and dates before 1970 are read too. Line breaks and non-ASCII bytes in a quoted-printable body stay as they are. Empty entries in an address list are skipped.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
