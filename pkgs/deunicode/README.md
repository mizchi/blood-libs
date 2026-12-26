# deunicode

Turns any character into ASCII that reads much the same.

A port of the Rust crate [`deunicode`](https://crates.io/crates/deunicode) 1.6.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@deunicode-v0.1.1 --path pkgs/deunicode
```

```blood
deunicode.ascii("Straße, 中国 한글 ☃") // => "Strasse, Zhong Guo hangeul snowman"
deunicode.ascii("a\u{e000}", "?") // => "a?"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `ascii` | 64 KiB in many scripts | `deunicode` 1.6.2 | 1.32 |
<!-- /speed -->

## Licence

BSD-3-Clause. The copyright notices of the original are in [LICENSE](LICENSE).
