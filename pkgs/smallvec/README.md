# smallvec

An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`).

A port of the Rust crates [`smallvec`](https://crates.io/crates/smallvec) 1.16.7, [`tinyvec`](https://crates.io/crates/tinyvec) 1.13.3 and [`arrayvec`](https://crates.io/crates/arrayvec) 0.7.9. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@smallvec-v0.1.0 --path pkgs/smallvec
```

```blood
let v = smallvec.SmallVec.new<u64, [u64; 4]>()
for i in 0..4 { v.push(i) }
v.spilled() // => false
v.push(4)
v.spilled() // => true
v.view_of()[4] // => 4
```

## Differences from the crates

The capacity is one of 2, 4, 8, 16 and 32. Once emptied, the array goes back from the heap to its inline storage.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
