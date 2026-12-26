# grid

A two-dimensional grid that grows and shrinks by whole rows and columns, and turns.

A port of the Rust crate [`grid`](https://crates.io/crates/grid) 0.18.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@grid-v0.1.0 --path pkgs/grid
```

```blood
let g: grid.Grid<u64> = grid.Grid.from_vec([1, 2, 3, 4, 5, 6], 3)
g.push_row([7, 8, 9])
g.insert_col(0, [0, 0, 0])
assert g.rows() == 3 && g.cols() == 4 && g.get_view(2, 3) is .Some(9)
assert g.remove_row(1) == .Some([0, 4, 5, 6])
g.rotate_right()
let first: Vec<u64> = []
g.for_each_in_row(0) { x => first.push(x) }
first // => [0, 0]
```

## Differences from the crate

- `from_columns` makes a grid that keeps columns together in memory. It takes the number of rows. In the crate, `from_vec_with_order` takes the number of columns.
- Rows and columns are visited with a closure (`for_each_in_row`, `for_each_in_col`, `for_each`), not with an iterator.
- There is no `grid!` macro.
- For numbers and arithmetic on whole arrays, use [`ndarray`](../ndarray).

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
