# zopfli

Takes its time to make Deflate, zlib or gzip data as small as it can.

A port of the Rust crate [`zopfli`](https://crates.io/crates/zopfli) 0.8.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@zopfli-v0.1.0 --path pkgs/zopfli
```

```blood
let options = zopfli.Options {}
let text = std.text.repeat("round and round it goes, ", 40)
let packed = zopfli.deflate(text, options)
packed.len() // => 30
std.compress.deflate.inflate_raw(packed, 1000)?.len() // => 1000
```

## Differences from the crate

The output is the same as that of the crate, to the byte. The search for matches is done once per block and reused. There is no writing bit by bit: all goes in and all comes out. Nor is there a setting to force a single block type (`BlockType`).

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
