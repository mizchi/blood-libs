# borsh

The Borsh of NEAR and Solana. Each value has only one form, so it can be hashed.

A port of the Rust crate [`borsh`](https://crates.io/crates/borsh) 1.9.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@borsh-v0.1.0 --path pkgs/borsh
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

## Differences from the crate

Instead of deriving, values are written and read one at a time.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
