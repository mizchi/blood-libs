# aes

The AES-128, 192 and 256 block ciphers. The modes are in `cipher`.

No memory is read at a place that depends on the key or the data, so timing shows nothing about them. Blood gives packages no AES instructions, so this is a software AES. It is fastest where 16 blocks can go at once: CTR, CBC decryption, CFB decryption and GCM-SIV.

A port of the Rust crate [`aes`](https://crates.io/crates/aes) 0.9.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@aes-v0.1.0 --path pkgs/aes
```

```blood
let key = aes.Aes.new(b"0123456789abcdef")?
let block = b"sixteen byte msg".to_vec()
key.encrypt(mut block)
key.decrypt(mut block)
block // => b"sixteen byte msg"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `ctr` | AES-128-CTR of 64 KiB | `aes` 0.9.4 | 0.0010 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
