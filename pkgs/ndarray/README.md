# ndarray

Multi-dimensional arrays. Slicing and transposing do not copy.

A port of the Rust crate [`ndarray`](https://crates.io/crates/ndarray) 0.17.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ndarray-v0.1.0 --path pkgs/ndarray
```

```blood
let a = ndarray.Array.from_fn([2, 3]) { at => at[0] * 10 + at[1] }
a.view().transpose().at([2, 1]) // => 12
a.view().slice(1, 0, 3, 2).to_array().elements() // => [0, 2, 10, 12]
```

## Differences from the crate

At most 6 axes. The matrix product is for `f64` only. In Blood 0.0.22 a function cannot return a view that it made itself.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
