# smawk

Finds where the minimum of each column of a totally monotone matrix is, in linear time.

A port of the Rust crate [`smawk`](https://crates.io/crates/smawk) 0.3.3. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@smawk-v0.1.0 --path pkgs/smawk
```

```blood
smawk.row_minima(3, 3, { (i: u64, j: u64) -> u64 => if i > j { i - j } else { j - i } }) // => [0, 1, 2]
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
