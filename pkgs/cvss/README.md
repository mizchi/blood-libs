# cvss

Reads the notation of CVSS 2.0, 3.0, 3.1 and 4.0, the severity of vulnerabilities, and computes the score.

A port of the Rust crate [`cvss`](https://crates.io/crates/cvss) 3.0.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@cvss-v0.1.0 --path pkgs/cvss
```

```blood
let flaw = cvss.parse("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:H/I:H/A:H/E:P")?
flaw.base() // => 9.6
flaw.score() // => 9.1
flaw.severity() // => .Critical
flaw.get("UI") // => .Some("R")
```

## Differences from the crate

A missing base metric is an error in version 3 too. Lowercase values are not accepted. `score` uses all the metrics given (for versions 2 and 3 the crate gives only the base score).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
