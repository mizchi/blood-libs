# deunicode

Turns any character into ASCII that reads much the same.

A port of the Rust crate [`deunicode`](https://crates.io/crates/deunicode) 1.6.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@deunicode-v0.1.0 --path pkgs/deunicode
```

```blood
deunicode.ascii("Straße, 中国 한글 ☃") // => "Strasse, Zhong Guo hangeul snowman"
deunicode.ascii("a\u{e000}", "?") // => "a?"
```

## Licence

BSD-3-Clause. The copyright notices of the original are in [LICENSE](LICENSE).
