# smallvec

An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`).

A port of the Rust crates [`smallvec`](https://crates.io/crates/smallvec) 1.16.7, [`tinyvec`](https://crates.io/crates/tinyvec) 1.13.3 and [`arrayvec`](https://crates.io/crates/arrayvec) 0.7.9. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@smallvec-v0.1.1 --path pkgs/smallvec
```

```blood
let v = smallvec.SmallVec.new<u64, [u64; 4]>()
for i in 0..4 { v.push(i) }
v.spilled() // => false
v.push(4)
v.spilled() // => true
v.view_of()[4] // => 4
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `push` | Fill 2,000 lists of 4 numbers without the heap | `smallvec` 1.16.7 | 0.87 |
| `spill` | Fill 1,000 lists of 8 numbers, 4 of them without the heap | `smallvec` 1.16.7 | 0.85 |
<!-- /speed -->

## Differences from the crates

The capacity is one of 2, 4, 8, 16 and 32. Once emptied, the array goes back from the heap to its inline storage.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
