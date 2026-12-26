# bit_vec

A vector of bits that grows and shrinks at any place, with logic on whole words.

A port of the Rust crate [`bit-vec`](https://crates.io/crates/bit-vec) 0.8.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bit_vec-v0.1.0 --path pkgs/bit_vec
```

```blood
let v = bit_vec.BitVec.from_fn(100) { i => i % 3 == 0 }
v.push(true)
let _ = v.and(bit_vec.BitVec.from_fn(101) { i => i % 2 == 0 })
assert v.len() == 101 && v.count_ones() == 18
let small = bit_vec.BitVec.from_bytes([0b1010_0000])
small.truncate(4)
"$small" // => "1010"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `logic` | Or, and, xor and count of 100,000 bits | `bit-vec` 0.8.0 | 1.26 |
| `push` | Push 20,000 bits and set 5,000 | `bit-vec` 0.8.0 | 1.78 |
| `read` | Read 100,000 bits one by one | `bit-vec` 0.8.0 | 1.06 |
<!-- /speed -->

## Differences from the crate

- Words have 64 bits. There is no choice of another size.
- `nor` and `xnor` of 0.8.0 report a change whenever the length is not a multiple of the word size, even if nothing changed. The port reports what happened.
- After `split_off`, `count_zeros` of 0.8.0 can count more zeros than there are bits, because an empty word is left over. The port has no such word.
- `for_each_set` calls a closure with the index of every bit that is set. The crate has no such function.
- A set of numbers is `std.bit` or `pkg/bitmap`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
