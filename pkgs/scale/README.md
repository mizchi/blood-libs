# scale

The SCALE of Polkadot. Writes lengths and integers marked as compact in as few bytes as they fit in.

A port of the Rust crate [`parity-scale-codec`](https://crates.io/crates/parity-scale-codec) 3.8.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@scale-v0.1.1 --path pkgs/scale
```

```blood
let w = scale.Writer.new()
w.compact(16384)
w.str("né")
let r = scale.Reader.new(w.finish())
r.compact()? // => 16384
r.str()? // => "né"
r.finish()?
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `read` | 1,000 records | `parity-scale-codec` 3.8.0 | 1.10 |
| `write` | 1,000 records | `parity-scale-codec` 3.8.0 | 1.37 |
<!-- /speed -->

## Differences from the crate

Instead of deriving, values are written and read one at a time. `Writer` is the fast way to write many of them. `push_str` and the like append single ones to a `Vec<u8>`. Compact integers go up to 64 bits.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
