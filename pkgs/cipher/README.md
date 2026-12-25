# cipher

- `ctr`, `cbc`, `ecb`, `cfb-mode`: Modes for block ciphers. CBC and ECB pad with PKCS #7.
- `ccm`: CCM, which also authenticates. Fails if the data was tampered with.
- `cmac`: Authentication codes made with a block cipher.
- `aes-kw`: Wraps one key with another (RFC 3394 and 5649).

Ports of the Rust crates [`ctr`](https://crates.io/crates/ctr) 0.10.1, [`cbc`](https://crates.io/crates/cbc) 0.2.1, [`ecb`](https://crates.io/crates/ecb) 0.2.1, [`ccm`](https://crates.io/crates/ccm) 0.6.1, [`cmac`](https://crates.io/crates/cmac) 0.8.0, [`aes-kw`](https://crates.io/crates/aes-kw) 0.3.1 and [`cfb-mode`](https://crates.io/crates/cfb-mode) 0.9.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@cipher-v0.1.0 --path pkgs/cipher
```

## ctr, cbc, ecb, cfb-mode

```blood
let key = aes.Aes.new(b"0123456789abcdef")?
let iv = [7u8; 16]
let sealed = cipher.cbc_encrypt<aes.Aes>(key, iv, b"hello")?
sealed.len() // => 16
cipher.cbc_decrypt<aes.Aes>(key, iv, sealed)? // => b"hello"
let stream = cipher.ctr<aes.Aes>(key, iv, b"hello")?
cipher.ctr<aes.Aes>(key, iv, stream)? // => b"hello"
```

## ccm

```blood
let key = aes.Aes.new(b"0123456789abcdef")?
let nonce = [1u8; 13]
let sealed = cipher.ccm_seal<aes.Aes>(key, nonce, b"header", b"hello")?
cipher.ccm_open<aes.Aes>(key, nonce, b"header", sealed)? // => b"hello"
(try cipher.ccm_open<aes.Aes>(key, nonce, b"other", sealed)) is .Err(_) // => true
```

## cmac

```blood
let key = aes.Aes.new(b"0123456789abcdef")?
cipher.cmac<aes.Aes>(key, b"message").len() // => 16
```

## aes-kw

```blood
let outer = aes.Aes.new(b"0123456789abcdef")?
let wrapped = cipher.wrap<aes.Aes>(outer, b"fedcba9876543210")?
wrapped.len() // => 24
cipher.unwrap<aes.Aes>(outer, wrapped)? // => b"fedcba9876543210"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `cbc_decrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 0.0014 |
| `cbc_encrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 0.0036 |
| `ccm` | AES-128-CCM of 64 KiB | `ccm` 0.6.1 | 0.0025 |
| `cmac` | AES-128-CMAC of 64 KiB | `cmac` 0.8.0 | 0.0033 |
| `key_wrap` | Wrap 200 keys of 32 bytes | `aes-kw` 0.3.1 | 0.0057 |
<!-- /speed -->

## Licence

MIT. The copyright notices of the originals are in [LICENSE](LICENSE).
