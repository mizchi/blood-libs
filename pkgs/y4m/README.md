# y4m

Uncompressed video (YUV4MPEG2). Reads and writes one frame at a time.

A port of the Rust crate [`y4m`](https://crates.io/crates/y4m) 0.8.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@y4m-v0.1.0 --path pkgs/y4m
```

```blood
let r = y4m.read("YUV4MPEG2 W2 H2 F25:1 C420jpeg\nFRAME\nabcdef")?
"${r.header.width}x${r.header.height}" // => "2x2"
let .Some(frame) = r.next()? else { assert false; return }
std.bytes.to_str(frame.y)? // => "abcd"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `copy` | Read and write 20 frames of 160 x 120 | `y4m` 0.8.0 | 1.15 |
<!-- /speed -->

## Differences from the crate

Also reads depths of 9, 14 and 16 bits, and greyscale of 9 bits or more. Unknown fields are kept even if they do not start with `X`. A file cut off before a frame header is told apart from the end.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
