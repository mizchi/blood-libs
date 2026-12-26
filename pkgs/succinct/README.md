# succinct

Data in hardly more bits than it needs, which can still be searched as it is: bits with counting, sorted numbers, and lists that answer questions about any part of them.

A port of the Rust crate [`sucds`](https://crates.io/crates/sucds) 0.11.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@succinct-v0.1.0 --path pkgs/succinct
```

```blood
let bits = succinct.RankBits.from_ones([2, 3, 7], 10)
bits.rank1(7) // => 2
bits.select1(2) // => .Some(7)
let times = succinct.EliasFano.new([3, 8, 8, 1000])?
times.next(9) // => .Some(1000)
times.rank(9) // => 3
```

A `WaveletMatrix` counts, finds and ranks the values in any part of a list:

```blood
let w = succinct.WaveletMatrix.new([5, 1, 4, 1, 3])
w.count(0, 4, 1) // => 2
// The median of the last three.
w.quantile(2, 5, 1) // => .Some(3)
w.count_below(0, 5, 4) // => 3
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `elias_fano` | Pack 10,000 rising numbers, read them, find 5,000 others | `sucds` 0.11.0 | 2.25 |
| `rank_select` | 10,000 ranks and selects in 256 K bits | `sucds` 0.11.0 | 1.21 |
| `wavelet` | Ranks, selects and medians in 10,000 numbers | `sucds` 0.11.0 | 0.99 |
<!-- /speed -->

## Differences from the crate

| Here | In the crate |
| --- | --- |
| `RankBits` | `BitVector` and `Rank9Sel` |
| `EliasFano` | `EliasFano` with ranks |
| `PackedNumbers` | `CompactVector` |
| `WaveletMatrix` | `WaveletMatrix` |

`DArray`, `SArray`, `DacsByte`, `DacsOpt` and `PrefixSummedEliasFano` are not here, nor is reading and writing bytes. A wavelet matrix takes the numbers themselves, and `count_below` is new.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
