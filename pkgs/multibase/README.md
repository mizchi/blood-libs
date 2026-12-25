# multibase

- `multibase`: Encodings whose first character tells the base.
- `multihash`: Hashes prefixed with their kind and length.
- `unsigned-varint`: Variable-length numbers, 7 bits at a time.
- `base62`: Writes numbers briefly, with letters and digits only.

Ports of the Rust crates [`unsigned-varint`](https://crates.io/crates/unsigned-varint) 0.8.0, [`multihash`](https://crates.io/crates/multihash) 0.19.5, [`multibase`](https://crates.io/crates/multibase) 0.9.3 and [`base62`](https://crates.io/crates/base62) 2.3.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@multibase-v0.1.0 --path pkgs/multibase
```

## multibase

```blood
multibase.encode(b"yes mani !", .Base58Btc) // => "z7paNL19xttacUY"
multibase.decode("z7paNL19xttacUY")?.data // => b"yes mani !"
```

Differences: There is no identity, base45 or base256emoji.

## multihash

```blood
let m = multibase.Multihash { code: 0x12, digest: b"abcd".to_vec() }
multibase.Multihash.from_bytes(m.to_bytes())?.code // => 0x12
```

## unsigned-varint

```blood
let out: Vec<u8> = []
multibase.push_varint(mut out, 300)
multibase.read_varint(out)? // => (300, 2)
```

## base62

```blood
multibase.base62(1000) // => "G8"
multibase.from_base62("G8")? // => 1000
```

Differences: Up to `u64` (the crate goes up to `u128`).

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `base32` | Encode 64 KiB | `multibase` 0.9.3 | 0.13 |
| `base32_decode` | Decode 102 KiB of text | `multibase` 0.9.3 | 0.08 |
| `base62` | 1,000 numbers | `base62` 2.3.0 | 0.25 |
| `varint` | Write and read 10,000 numbers | `unsigned-varint` 0.8.0 | 1.46 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
