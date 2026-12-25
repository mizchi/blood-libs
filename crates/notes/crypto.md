# Cryptography, hashes and encodings

AES is implemented without table lookups: its timing does not depend on the key or the plaintext, but it is slow. When speed matters, use AES-GCM or ChaCha20-Poly1305 from the standard `std.crypto`. DES, Blowfish, Twofish, RIPEMD-160 and ECB are there to read old formats.

### aes

`playground.aes` · #307 · The AES-128, 192 and 256 block ciphers. The modes are in `playground.cipher`.

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
let block = b"sixteen byte msg".to_vec()
key.encrypt(mut block)
key.decrypt(mut block)
block // => b"sixteen byte msg"
```

### ctr

`playground.cipher` · #417, cbc #548, ecb #1429, cfb-mode #2843 · Modes for block ciphers. CBC and ECB pad with PKCS #7.

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
let iv = [7u8; 16]
let sealed = playground.cipher.cbc_encrypt<playground.aes.Aes>(key, iv, b"hello")?
sealed.len() // => 16
playground.cipher.cbc_decrypt<playground.aes.Aes>(key, iv, sealed)? // => b"hello"
let stream = playground.cipher.ctr<playground.aes.Aes>(key, iv, b"hello")?
playground.cipher.ctr<playground.aes.Aes>(key, iv, stream)? // => b"hello"
```

### ccm

`playground.cipher` · #1901 · CCM, which also authenticates. Fails if the data was tampered with.

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
let nonce = [1u8; 13]
let sealed = playground.cipher.ccm_seal<playground.aes.Aes>(key, nonce, b"header", b"hello")?
playground.cipher.ccm_open<playground.aes.Aes>(key, nonce, b"header", sealed)? // => b"hello"
(try playground.cipher.ccm_open<playground.aes.Aes>(key, nonce, b"other", sealed)) is .Err(_) // => true
```

### cmac

`playground.cipher` · #1961 · Authentication codes made with a block cipher.

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
playground.cipher.cmac<playground.aes.Aes>(key, b"message").len() // => 16
```

### aes-kw

`playground.cipher` · #2350 · Wraps one key with another (RFC 3394 and 5649).

```blood
let outer = playground.aes.Aes.new(b"0123456789abcdef")?
let wrapped = playground.cipher.wrap<playground.aes.Aes>(outer, b"fedcba9876543210")?
wrapped.len() // => 24
playground.cipher.unwrap<playground.aes.Aes>(outer, wrapped)? // => b"fedcba9876543210"
```

### aes-gcm-siv

`playground.gcm_siv` · #1841 · Authenticated encryption that holds up better when a nonce is reused (RFC 8452).

```blood
let key = [3u8; 32]
let sealed = playground.gcm_siv.seal(key, [0u8; 12], b"", b"hello")?
playground.gcm_siv.open(key, [0u8; 12], b"", sealed)? // => b"hello"
```

### salsa20

`playground.salsa20` · #861, crypto_secretbox #2024 · Salsa20, XSalsa20 and the secretbox of NaCl.

```blood
let key = [3u8; 32]
let sealed = playground.salsa20.seal(key, [0u8; 24], b"hello")?
sealed.len() // => 21
playground.salsa20.open(key, [0u8; 24], sealed)? // => b"hello"
```

### des

`playground.des` · #1431 · DES and 3DES.

```blood
let key = playground.des.TripleDes.new(b"0123456789abcdefghijklmn")?
let sealed = playground.cipher.cbc_encrypt<playground.des.TripleDes>(key, [0u8; 8], b"old data")?
playground.cipher.cbc_decrypt<playground.des.TripleDes>(key, [0u8; 8], sealed)? // => b"old data"
```

### blowfish

`playground.blowfish` · #1223 · Blowfish. Keys are 4 to 56 bytes.

```blood
let key = playground.blowfish.Blowfish.new(b"secret")?
let sealed = playground.cipher.ecb_encrypt<playground.blowfish.Blowfish>(key, b"old data")
playground.cipher.ecb_decrypt<playground.blowfish.Blowfish>(key, sealed)? // => b"old data"
```

### bcrypt

`playground.blowfish` · #2034 · Password hashes. For new work, the standard `argon2id` is recommended.

```blood
let hash = playground.blowfish.bcrypt(b"password", [5u8; 16], 4)?
hash.starts_with("$$2b$$04$$") // => true
playground.blowfish.bcrypt_verify(b"password", hash)? // => true
playground.blowfish.bcrypt_verify(b"Password", hash)? // => false
```

Differences: Refuses passwords that contain a zero byte. Anything after 72 bytes is ignored, as with `hash` in the crate.

### twofish

`playground.twofish` · #2872 · Twofish. Keys are 16, 24 or 32 bytes.

```blood
let key = playground.twofish.Twofish.new(b"0123456789abcdef")?
let sealed = playground.cipher.cbc_encrypt<playground.twofish.Twofish>(key, [0u8; 16], b"hello")?
playground.cipher.cbc_decrypt<playground.twofish.Twofish>(key, [0u8; 16], sealed)? // => b"hello"
```

### ripemd

`playground.ripemd` · #1484 · RIPEMD-160.

```blood
std.enc.hex_str(playground.ripemd.ripemd160(b"abc")) // => "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"
```

### murmur3

`playground.murmur3` · #1877 · The 32-bit version of MurmurHash3 and its 128-bit version for x64.

```blood
playground.murmur3.hash32(b"hello") // => 0x248BFA47
```

Differences: There is no 128-bit version for x86.

### cityhash-rs

`playground.cityhash` · #2653 · The 128-bit version of CityHash. Version 1.0.2, which ClickHouse uses, is available too.

```blood
playground.cityhash.hash128(b"hello", .V102) == playground.cityhash.hash128(b"hello", .V102) // => true
```

### totp-rs

`playground.otp` · #2882 · The 6-digit codes of authenticator apps (HOTP and TOTP).

```blood
let t = playground.otp.Totp { secret: b"12345678901234567890".to_vec() }
t.code(1000) // => playground.otp.hotp(b"12345678901234567890", 33)
t.check(t.code(1000), 1040) // => .Some(33)
```

### bip39

`playground.bip39` · #2659 · Turns random numbers into a list of English words.

```blood
playground.bip39.encode([0u8; 16])?.ends_with("abandon about") // => true
```

Differences: Only the English word list.

### ulid

`playground.ulid` · #1194 · 128-bit identifiers that sort by time.

```blood
let id = playground.ulid.Ulid.new(1700000000000, (1, 2))
playground.ulid.parse(id.to_str())?.millis() // => 1700000000000
```

Differences: Refuses strings that exceed 128 bits.

### nanoid

`playground.nanoid` · #2611 · Short random identifiers that are safe in URLs.

```blood
let r = std.rand.seeded(1) // in real use, take a seed that cannot be guessed
let id = playground.nanoid.generate(21, playground.nanoid.URL, { mut b => for i in 0..b.len() { b[i] = r.below(256).to_u8() } })
id.len() // => 21
```

### bech32

`playground.bech32` · #1295 · Bech32, Bech32m and segwit addresses.

```blood
let a = playground.bech32.decode_segwit("bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")?
a.version // => 0
a.program.len() // => 20
```

Differences: Refuses data whose leftover bits are not 0.

### multibase

`playground.multibase` · #2562 · Encodings whose first character tells the base.

```blood
playground.multibase.encode(b"yes mani !", .Base58Btc) // => "z7paNL19xttacUY"
playground.multibase.decode("z7paNL19xttacUY")?.data // => b"yes mani !"
```

Differences: There is no identity, base45 or base256emoji.

### multihash

`playground.multibase` · #2519 · Hashes prefixed with their kind and length.

```blood
let m = playground.multibase.Multihash { code: 0x12, digest: b"abcd".to_vec() }
playground.multibase.Multihash.from_bytes(m.to_bytes())?.code // => 0x12
```

### unsigned-varint

`playground.multibase` · #2156 · Variable-length numbers, 7 bits at a time.

```blood
let out: Vec<u8> = []
playground.multibase.push_varint(mut out, 300)
playground.multibase.read_varint(out)? // => (300, 2)
```

### base62

`playground.multibase` · #2806 · Writes numbers briefly, with letters and digits only.

```blood
playground.multibase.base62(1000) // => "G8"
playground.multibase.from_base62("G8")? // => 1000
```

Differences: Up to `u64` (the crate goes up to `u128`).

### z85

`playground.z85` · #2726 · The Base85 of ZeroMQ.

```blood
playground.z85.encode([0x86u8, 0x4F, 0xD2, 0x6F, 0xB5, 0x59, 0xF7, 0x5B]) // => "HelloWorld"
```

### quoted_printable

`playground.quoted_printable` · #1598 · An encoding for the bodies of emails.

```blood
playground.quoted_printable.encode("café = 1") // => "caf=C3=A9 =3D 1"
```

### email-encoding

`playground.mail_word` · #1948 · Puts Japanese and other non-ASCII text into email headers (RFC 2047).

```blood
let word = playground.mail_word.encode("日本語")
playground.mail_word.decode(word) // => "日本語"
playground.mail_word.encode("plain") // => "plain"
```
