# interner

Gives equal strings the same small number. The text is packed into one buffer.

A port of the Rust crate [`string-interner`](https://crates.io/crates/string-interner) 0.20.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@interner-v0.1.1 --path pkgs/interner
```

```blood
let names = interner.Interner.new()
let a = names.intern("alpha")
let _ = names.intern("beta")
names.intern("alpha") // => a
assert names.resolve(a) is .Some("alpha")
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `intern` | 10,000 words, 1,000 of them different | `string-interner` 0.20.0 | 0.78 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
