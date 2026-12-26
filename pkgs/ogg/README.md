# ogg

The Ogg container. Takes out and writes the packets of Opus, Vorbis and others.

A port of the Rust crate [`ogg`](https://crates.io/crates/ogg) 0.9.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ogg-v0.1.1 --path pkgs/ogg
```

```blood
let w = ogg.Writer.new()
w.push(7, b"OpusHead", 0, .Page)
w.push(7, b"sound", 960, .Stream)
let r = ogg.Reader.new(w.finish())
let .Some(head) = r.next()? else { assert false; return }
std.bytes.to_str(head.data)? // => "OpusHead"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `read` | 200 packets, 120 KiB | `ogg` 0.9.2 | 2.78 |
| `write` | 200 packets, 120 KiB | `ogg` 0.9.2 | 3.04 |
<!-- /speed -->

## Differences from the crate

Only the last packet that ends in a page has a `position`. A file cut off inside a page header is an error (the crate ends silently). `finish` also writes what is left of streams that were not marked as ended (the crate loses it).

## Licence

BSD-3-Clause. The copyright notices of the original are in [LICENSE](LICENSE).
