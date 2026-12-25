# borsh

The Borsh of NEAR and Solana. Each value has only one form, so it can be hashed.

A port of the Rust crate [`borsh`](https://crates.io/crates/borsh) 1.9.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@borsh-v0.1.0 --path pkgs/borsh
```

```blood
let out: Vec<u8> = []
out.push_u16_le(258)
borsh.push_str(mut out, "né")
let r = borsh.Reader.new(out)
r.u16()? // => 258
r.str()? // => "né"
r.finish()?
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `read` | 1,000 records | `borsh` 1.9.0 | 2.63 |
| `write` | 1,000 records | `borsh` 1.9.0 | 0.35 |
<!-- /speed -->

## Differences from the crate

Instead of deriving, values are written and read one at a time.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
