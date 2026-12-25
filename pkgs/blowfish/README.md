# blowfish

- `blowfish`: Blowfish. Keys are 4 to 56 bytes.
- `bcrypt`: Password hashes. For new work, the standard `argon2id` is recommended.

Ports of the Rust crates [`blowfish`](https://crates.io/crates/blowfish) 0.10.0 and [`bcrypt`](https://crates.io/crates/bcrypt) 0.19.3. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@blowfish-v0.1.1 --path pkgs/blowfish
```

## blowfish

```blood
let key = blowfish.Blowfish.new(b"secret")?
let sealed = cipher.ecb_encrypt<blowfish.Blowfish>(key, b"old data")
cipher.ecb_decrypt<blowfish.Blowfish>(key, sealed)? // => b"old data"
```

## bcrypt

```blood
let hash = blowfish.bcrypt(b"password", [5u8; 16], 4)?
hash.starts_with("$$2b$$04$$") // => true
blowfish.bcrypt_verify(b"password", hash)? // => true
blowfish.bcrypt_verify(b"Password", hash)? // => false
```

Differences: Refuses passwords that contain a zero byte. Anything after 72 bytes is ignored, as with `hash` in the crate.

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `bcrypt` | bcrypt with cost 5 | `bcrypt` 0.19.3 | 0.95 |
| `cbc` | Blowfish-CBC of 64 KiB | `blowfish` 0.10.0 | 1.00 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
