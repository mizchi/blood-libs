# rlp

The RLP of Ethereum. Writes nested byte strings and lists in the only form there is.

A port of the Rust crate [`rlp`](https://crates.io/crates/rlp) 0.6.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@rlp-v0.1.0 --path pkgs/rlp
```

```blood
let v = rlp.Value.List { items: [.Bytes { data: b"cat".to_vec() }, rlp.uint(1024)] }
std.enc.hex_str(rlp.encode(v)) // => "c783636174820400"
rlp.decode(rlp.encode(v))? is .List { items } && items[1].as_u64() == .Some(1024) // => true
```

## Differences from the crate

`decode` also checks that lengths and contents fit exactly throughout (the crate checks only the parts you look at). Nesting goes up to 128 levels.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
