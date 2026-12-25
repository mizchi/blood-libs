# scale

The SCALE of Polkadot. Writes lengths and integers marked as compact in as few bytes as they fit in.

A port of the Rust crate [`parity-scale-codec`](https://crates.io/crates/parity-scale-codec) 3.8.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@scale-v0.1.0 --path pkgs/scale
```

```blood
let out: Vec<u8> = []
scale.push_compact(mut out, 16384)
scale.push_str(mut out, "né")
let r = scale.Reader.new(out)
r.compact()? // => 16384
r.str()? // => "né"
r.finish()?
```

## Differences from the crate

Instead of deriving, values are written and read one at a time. Compact integers go up to 64 bits.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
