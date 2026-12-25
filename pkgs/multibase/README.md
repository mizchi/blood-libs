# multibase

- `multibase`: Encodings whose first character tells the base.
- `multihash`: Hashes prefixed with their kind and length.
- `unsigned-varint`: Variable-length numbers, 7 bits at a time.
- `base62`: Writes numbers briefly, with letters and digits only.

Ports of the Rust crates [`unsigned-varint`](https://crates.io/crates/unsigned-varint) 0.8.0, [`multihash`](https://crates.io/crates/multihash) 0.19.5, [`multibase`](https://crates.io/crates/multibase) 0.9.3 and [`base62`](https://crates.io/crates/base62) 2.3.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@multibase-v0.1.0 --path pkgs/multibase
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

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
