# ndarray

Multi-dimensional arrays. Slicing and transposing do not copy.

A port of the Rust crate [`ndarray`](https://crates.io/crates/ndarray) 0.17.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ndarray-v0.1.1 --path pkgs/ndarray
```

```blood
let a = ndarray.Array.from_fn([2, 3]) { at => at[0] * 10 + at[1] }
a.view().transpose().at([2, 1]) // => 12
a.view().slice(1, 0, 3, 2).to_array().elements() // => [0, 2, 10, 12]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `dot` | Multiply 64 x 64 matrices | `ndarray` 0.17.2 | 0.05 |
| `fold_axis` | Sum the columns of a 256 x 256 array | `ndarray` 0.17.2 | 0.21 |
<!-- /speed -->

## Differences from the crate

At most 6 axes. The matrix product is for `f64` only. In Blood 0.0.23 a function cannot return a view that it made itself.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
