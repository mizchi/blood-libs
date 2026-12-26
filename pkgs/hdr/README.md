# hdr

A histogram that counts values over a wide range with a fixed number of significant digits. Quantiles, merging, subtraction, and the V2 format (also compressed with zlib).

A port of the Rust crate [`hdrhistogram`](https://crates.io/crates/hdrhistogram) 7.6.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@hdr-v0.1.1 --path pkgs/hdr
```

```blood
let h = hdr.Histogram.new()
for ms in 1u64..=1000 { h.record(ms * 1000)? }
h.quantile(0.5) // => 500223
let back = hdr.decode(h.encode_compressed())?
back.quantile(0.99) // => 990207
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `encode` | Write a histogram of 10,000 values | `hdrhistogram` 7.6.0 | 1.44 |
| `record` | Record 10,000 values, read 4 quantiles | `hdrhistogram` 7.6.0 | 1.46 |
<!-- /speed -->

## Differences from the crate

Counts are `u64` only. The upper end of the buckets that use bit 63 is right (it is 1 too small in the Rust version). A failed `subtract` changes nothing (the Rust version subtracts part of it).
The 1.0 quantile does not become 0 when the count exceeds 2^53. Compressed data is checked down to the zlib checksum. The interval log (text) is not included.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
