# bincode

The binary data that Rust programs write with serde. Reads and writes bincode 1, bincode 2 and postcard.

A port of the Rust crates [`bincode`](https://crates.io/crates/bincode) 2.0.1 and [`postcard`](https://crates.io/crates/postcard) 1.2.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@bincode-v0.1.1 --path pkgs/bincode
```

```blood
let w = bincode.Writer.new(.Postcard)
w.u32(300)
w.str("hi")
let data = w.finish()
data // => [172, 2, 2, 104, 105]
let r = bincode.Reader.new(data, .Postcard)
(r.u32()?, r.str()?) // => (300, "hi")
r.finish()?
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `postcard` | Write 1,000 records | `postcard` 1.2.0 | 1.04 |
| `read` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 1.29 |
| `write` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 0.74 |
<!-- /speed -->

## Differences from the crates

Reading and writing cannot be derived from a type: values are read one at a time in the order they were written. For bincode only the default configuration is supported, without big-endian or 128-bit numbers. For the COBS of postcard, use `cobs`.

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
