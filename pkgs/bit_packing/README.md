# bit_packing

Lists of small numbers in as few bits as the largest one needs, packed and unpacked in blocks with SIMD. It is made for the sorted lists of numbers in a search index.

A port of the Rust crate [`bitpacking`](https://crates.io/crates/bitpacking) 0.9.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bit_packing-v0.1.0 --path pkgs/bit_packing
```

```blood
let ids: Vec<u32> = [1000 + 3 * i.to_u32() for i in 0..128u64]
let bits = bit_packing.width_sorted(ids, 0)
let bytes: Vec<u8> = []
bit_packing.pack_sorted(.Four, ids, 0, bits, mut bytes)
let back: Vec<u32> = Vec.filled(128, 0)
bit_packing.unpack_sorted(.Four, bytes, 0, bits, mut back)
assert back == ids
bytes.len() // => 160
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `pack` | Pack 10,240 numbers in rising order | `bitpacking` 0.9.3 | 1.14 |
| `unpack` | Unpack 10,240 numbers in rising order | `bitpacking` 0.9.3 | 0.94 |
<!-- /speed -->

## Differences from the crate

- The bytes are the same as those of the crate. `Lanes.One`, `.Four` and `.Eight` are `BitPacker1x`, `BitPacker4x` and `BitPacker8x`, with 32, 128 and 256 numbers in a block.
- The width is found by `width`, `width_sorted` and `width_strictly_sorted`, for every kind of `Lanes`.
- `pack` adds to a `Vec`, so that blocks can follow each other. `unpack` fills a slice.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
