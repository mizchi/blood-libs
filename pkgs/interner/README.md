# interner

Gives equal strings the same small number. The text is packed into one buffer.

A port of the Rust crate [`string-interner`](https://crates.io/crates/string-interner) 0.20.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@interner-v0.1.0 --path pkgs/interner
```

```blood
let names = interner.Interner.new()
let a = names.intern("alpha")
let _ = names.intern("beta")
names.intern("alpha") // => a
assert names.resolve(a) is .Some("alpha")
```

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
