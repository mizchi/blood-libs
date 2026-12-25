# public_suffix

Where the part of a domain that anyone can register under ends. Used for the scope of cookies, for example.

A port of the Rust crate [`publicsuffix`](https://crates.io/crates/publicsuffix) 2.3.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@public_suffix-v0.1.0 --path pkgs/public_suffix
```

```blood
let rules = public_suffix.Rules.parse("// ===BEGIN ICANN DOMAINS===\ncom\njp\n*.kawasaki.jp\n!city.kawasaki.jp")?
rules.domain("www.example.com") // => .Some("example.com")
rules.domain("a.b.c.kawasaki.jp") // => .Some("b.c.kawasaki.jp")
rules.suffix("city.kawasaki.jp") // => .Some("kawasaki.jp")
```

## Differences from the crate

The list of rules is not included: pass in the text of [publicsuffix.org](https://publicsuffix.org/list/). Upper and lower case are the same.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
