# des

DES and 3DES.

A port of the Rust crate [`des`](https://crates.io/crates/des) 0.9.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@des-v0.1.1 --path pkgs/des
```

```blood
let key = des.TripleDes.new(b"0123456789abcdefghijklmn")?
let sealed = cipher.cbc_encrypt<des.TripleDes>(key, [0u8; 8], b"old data")?
cipher.cbc_decrypt<des.TripleDes>(key, [0u8; 8], sealed)? // => b"old data"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `triple_cbc` | 3DES-CBC of 16 KiB | `des` 0.9.0 | 1.58 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
