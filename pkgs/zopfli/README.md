# zopfli

Takes its time to make Deflate, zlib or gzip data as small as it can.

A port of the Rust crate [`zopfli`](https://crates.io/crates/zopfli) 0.8.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@zopfli-v0.1.1 --path pkgs/zopfli
```

```blood
let options = zopfli.Options {}
let text = std.text.repeat("round and round it goes, ", 40)
let packed = zopfli.deflate(text, options)
packed.len() // => 30
std.compress.deflate.inflate_raw(packed, 1000)?.len() // => 1000
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `deflate` | 8 KiB of text, 5 iterations | `zopfli` 0.8.4 | 1.00 |
<!-- /speed -->

## Differences from the crate

The output is the same as that of the crate, to the byte. The search for matches is done once per block and reused. There is no writing bit by bit: all goes in and all comes out. Nor is there a setting to force a single block type (`BlockType`).

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
