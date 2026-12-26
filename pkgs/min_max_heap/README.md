# min_max_heap

A heap that gives the smallest and the largest element equally fast.

A port of the Rust crate [`min-max-heap`](https://crates.io/crates/min-max-heap) 1.3.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@min_max_heap-v0.1.0 --path pkgs/min_max_heap
```

```blood
let h: min_max_heap.MinMaxHeap<u64> = min_max_heap.MinMaxHeap.from_vec([5, 1, 9, 3])
h.push(7)
assert h.pop_max() == .Some(9) && h.pop_min() == .Some(1)
assert h.push_pop_max(4) == 7
h.into_sorted() // => [3, 4, 5]
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Heap order for 10,000 numbers | `min-max-heap` 1.3.0 | 1.06 |
| `push_pop` | Push 5,000 and pop from both ends | `min-max-heap` 1.3.0 | 1.60 |
<!-- /speed -->

## Differences from the crate

- Changing the smallest or largest element in place is not there: take it out with `replace_min` or `replace_max` and put another one in.
- There are no draining iterators: use `pop_min` or `pop_max` in a loop, or `into_sorted`.
- A heap with one end is `std.BinaryHeap`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
