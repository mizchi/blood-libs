# seahash

A fast, non-cryptographic hash.

A port of the Rust crate [`seahash`](https://crates.io/crates/seahash) 4.1.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@seahash-v0.1.0 --path pkgs/seahash
```

```blood
seahash.hash(b"to be or not to be") // => 1988685042348123509
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `hash` | 64 KiB | `seahash` 4.1.0 | 1.00 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
