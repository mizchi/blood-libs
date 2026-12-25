# seahash

A fast, non-cryptographic hash.

A port of the Rust crate [`seahash`](https://crates.io/crates/seahash) 4.1.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@seahash-v0.1.0 --path pkgs/seahash
```

```blood
seahash.hash(b"to be or not to be") // => 1988685042348123509
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
