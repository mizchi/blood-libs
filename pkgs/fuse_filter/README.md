# fuse_filter

A set of numbers that sometimes says yes to one that is not in it, and never no to one that is. It is smaller and quicker to ask than a Bloom filter, but it cannot be changed once it is built. With 8 bits for each number, about one answer in 256 is wrong.

A port of the Rust crate [`xorf`](https://crates.io/crates/xorf) 0.13.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@fuse_filter-v0.1.0 --path pkgs/fuse_filter
```

```blood
let seen: fuse_filter.FuseFilter<u8> = fuse_filter.FuseFilter.build([3, 14, 159, 2653])?
assert seen.contains(159)
// For texts, build it from their hashes.
let words: fuse_filter.FuseFilter<u16> = fuse_filter.FuseFilter.build([std.hash.xxh64("apple", 0), std.hash.xxh64("fig", 0)])?
words.contains(std.hash.xxh64("fig", 0)) // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `build` | Build a filter of 50,000 numbers | `xorf` 0.13.0 | 0.84 |
| `contains` | Ask for 50,000 numbers | `xorf` 0.13.0 | 1.01 |
<!-- /speed -->

## Differences from the crate

- Only the binary fuse filters are ported: `BinaryFuse8`, `BinaryFuse16` and `BinaryFuse32` are `FuseFilter<u8>`, `<u16>` and `<u32>`. The crate also has the older xor and fuse filters, which are larger.
- By default the crate fills unused places with random numbers. The port leaves them at zero, like the crate without its feature `uniform-random`. With the same numbers in, both then hold the same prints.
- There is no `HashProxy`. Hash the keys first, as in the example.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
