# smawk

Finds where the minimum of each column of a totally monotone matrix is, in linear time.

A port of the Rust crate [`smawk`](https://crates.io/crates/smawk) 0.3.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@smawk-v0.1.1 --path pkgs/smawk
```

```blood
smawk.row_minima(3, 3, { (i: u64, j: u64) -> u64 => if i > j { i - j } else { j - i } }) // => [0, 1, 2]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `online` | Online column minima of 2,000 columns | `smawk` 0.3.3 | 0.89 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
