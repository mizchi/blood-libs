# borsh

The Borsh of NEAR and Solana. Each value has only one form, so it can be hashed.

A port of the Rust crate [`borsh`](https://crates.io/crates/borsh) 1.9.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@borsh-v0.1.1 --path pkgs/borsh
```

```blood
let w = borsh.Writer.new()
w.u16(258)
w.str("né")
let r = borsh.Reader.new(w.finish())
r.u16()? // => 258
r.str()? // => "né"
r.finish()?
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `read` | 1,000 records | `borsh` 1.9.0 | 2.10 |
| `write` | 1,000 records | `borsh` 1.9.0 | 0.84 |
<!-- /speed -->

## Differences from the crate

Instead of deriving, values are written and read one at a time. To append single values to a `Vec<u8>` you already have, there are `push_str`, `push_bool` and the like. `Writer` is about twice as fast, and `u16s`, `u32s` and `u64s` write a whole list of numbers faster than one at a time.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
