# public_suffix

Where the part of a domain that anyone can register under ends. Used for the scope of cookies, for example.

A port of the Rust crate [`publicsuffix`](https://crates.io/crates/publicsuffix) 2.3.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@public_suffix-v0.1.1 --path pkgs/public_suffix
```

```blood
let rules = public_suffix.Rules.parse("// ===BEGIN ICANN DOMAINS===\ncom\njp\n*.kawasaki.jp\n!city.kawasaki.jp")?
rules.domain("www.example.com") // => .Some("example.com")
rules.domain("a.b.c.kawasaki.jp") // => .Some("b.c.kawasaki.jp")
rules.suffix("city.kawasaki.jp") // => .Some("kawasaki.jp")
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `domain` | 1,000 names | `publicsuffix` 2.3.0 | 1.03 |
| `parse` | 1,700 rules | `publicsuffix` 2.3.0 | 1.92 |
<!-- /speed -->

## Differences from the crate

The list of rules is not included: pass in the text of [publicsuffix.org](https://publicsuffix.org/list/). Upper and lower case are the same. `domain_view` and `suffix_view` return a part of the name itself instead of a copy.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
