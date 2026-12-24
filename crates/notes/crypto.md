# 暗号・ハッシュ・符号

AES は表を引かない実装で、処理時間が鍵や平文に左右されない代わりに遅い。速さが要るときは、標準の `std.crypto` にある AES-GCM と ChaCha20-Poly1305 を使う。DES・Blowfish・Twofish・RIPEMD-160・ECB は、古い形式を読むためのもの。

### aes

`playground.aes` · #307 · AES-128・192・256 のブロック暗号。モードは `playground.cipher` にある。

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
let block = b"sixteen byte msg".to_vec()
key.encrypt(mut block)
key.decrypt(mut block)
block // => b"sixteen byte msg"
```

### ctr

`playground.cipher` · #417、cbc #548・ecb #1429・cfb-mode #2843 · ブロック暗号のモード。CBC と ECB は PKCS #7 で埋める。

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

`playground.cipher` · #1901 · 認証付きの CCM。改ざんがあれば失敗する。

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
let nonce = [1u8; 13]
let sealed = playground.cipher.ccm_seal<playground.aes.Aes>(key, nonce, b"header", b"hello")?
playground.cipher.ccm_open<playground.aes.Aes>(key, nonce, b"header", sealed)? // => b"hello"
(try playground.cipher.ccm_open<playground.aes.Aes>(key, nonce, b"other", sealed)) is .Err(_) // => true
```

### cmac

`playground.cipher` · #1961 · ブロック暗号で作る認証符号。

```blood
let key = playground.aes.Aes.new(b"0123456789abcdef")?
playground.cipher.cmac<playground.aes.Aes>(key, b"message").len() // => 16
```

### aes-kw

`playground.cipher` · #2350 · 鍵を別の鍵で包む(RFC 3394 と 5649)。

```blood
let outer = playground.aes.Aes.new(b"0123456789abcdef")?
let wrapped = playground.cipher.wrap<playground.aes.Aes>(outer, b"fedcba9876543210")?
wrapped.len() // => 24
playground.cipher.unwrap<playground.aes.Aes>(outer, wrapped)? // => b"fedcba9876543210"
```

### aes-gcm-siv

`playground.gcm_siv` · #1841 · nonce を使い回しても壊れにくい認証付き暗号(RFC 8452)。

```blood
let key = [3u8; 32]
let sealed = playground.gcm_siv.seal(key, [0u8; 12], b"", b"hello")?
playground.gcm_siv.open(key, [0u8; 12], b"", sealed)? // => b"hello"
```

### salsa20

`playground.salsa20` · #861、crypto_secretbox #2024 · Salsa20・XSalsa20 と、NaCl の secretbox。

```blood
let key = [3u8; 32]
let sealed = playground.salsa20.seal(key, [0u8; 24], b"hello")?
sealed.len() // => 21
playground.salsa20.open(key, [0u8; 24], sealed)? // => b"hello"
```

### des

`playground.des` · #1431 · DES と 3DES。

```blood
let key = playground.des.TripleDes.new(b"0123456789abcdefghijklmn")?
let sealed = playground.cipher.cbc_encrypt<playground.des.TripleDes>(key, [0u8; 8], b"old data")?
playground.cipher.cbc_decrypt<playground.des.TripleDes>(key, [0u8; 8], sealed)? // => b"old data"
```

### blowfish

`playground.blowfish` · #1223 · Blowfish。鍵は 4〜56 バイト。

```blood
let key = playground.blowfish.Blowfish.new(b"secret")?
let sealed = playground.cipher.ecb_encrypt<playground.blowfish.Blowfish>(key, b"old data")
playground.cipher.ecb_decrypt<playground.blowfish.Blowfish>(key, sealed)? // => b"old data"
```

### bcrypt

`playground.blowfish` · #2034 · パスワードのハッシュ。新しく作るなら標準の `argon2id` を勧める。

```blood
let hash = playground.blowfish.bcrypt(b"password", [5u8; 16], 4)?
hash.starts_with("$$2b$$04$$") // => true
playground.blowfish.bcrypt_verify(b"password", hash)? // => true
playground.blowfish.bcrypt_verify(b"Password", hash)? // => false
```

違い: 0 のバイトを含むパスワードを拒む。72 バイトより後は、実物の `hash` と同じく使われない。

### twofish

`playground.twofish` · #2872 · Twofish。鍵は 16・24・32 バイト。

```blood
let key = playground.twofish.Twofish.new(b"0123456789abcdef")?
let sealed = playground.cipher.cbc_encrypt<playground.twofish.Twofish>(key, [0u8; 16], b"hello")?
playground.cipher.cbc_decrypt<playground.twofish.Twofish>(key, [0u8; 16], sealed)? // => b"hello"
```

### ripemd

`playground.ripemd` · #1484 · RIPEMD-160。

```blood
std.enc.hex_str(playground.ripemd.ripemd160(b"abc")) // => "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"
```

### murmur3

`playground.murmur3` · #1877 · MurmurHash3 の 32 ビット版と x64 の 128 ビット版。

```blood
playground.murmur3.hash32(b"hello") // => 0x248BFA47
```

違い: x86 向けの 128 ビット版はない。

### cityhash-rs

`playground.cityhash` · #2653 · CityHash の 128 ビット版。ClickHouse が使う 1.0.2 も選べる。

```blood
playground.cityhash.hash128(b"hello", .V102) == playground.cityhash.hash128(b"hello", .V102) // => true
```

### totp-rs

`playground.otp` · #2882 · 認証アプリの 6 桁の番号(HOTP と TOTP)。

```blood
let t = playground.otp.Totp { secret: b"12345678901234567890".to_vec() }
t.code(1000) // => playground.otp.hotp(b"12345678901234567890", 33)
t.check(t.code(1000), 1040) // => .Some(33)
```

### bip39

`playground.bip39` · #2659 · 乱数を英単語の列にする。

```blood
playground.bip39.encode([0u8; 16])?.ends_with("abandon about") // => true
```

違い: 単語表は英語だけ。

### ulid

`playground.ulid` · #1194 · 時刻の順に並ぶ 128 ビットの番号。

```blood
let id = playground.ulid.Ulid.new(1700000000000, (1, 2))
playground.ulid.parse(id.to_str())?.millis() // => 1700000000000
```

違い: 128 ビットを超える文字列を拒む。

### nanoid

`playground.nanoid` · #2611 · URL に使える短い乱数の番号。

```blood
let r = std.rand.seeded(1) // 実際の用途では、推測できない種を使う
let id = playground.nanoid.generate(21, playground.nanoid.URL, { mut b => for i in 0..b.len() { b[i] = r.below(256).to_u8() } })
id.len() // => 21
```

### bech32

`playground.bech32` · #1295 · Bech32・Bech32m と、segwit のアドレス。

```blood
let a = playground.bech32.decode_segwit("bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")?
a.version // => 0
a.program.len() // => 20
```

違い: 余ったビットが 0 でないデータを拒む。

### multibase

`playground.multibase` · #2562 · 先頭の 1 文字で基数が分かる符号。

```blood
playground.multibase.encode(b"yes mani !", .Base58Btc) // => "z7paNL19xttacUY"
playground.multibase.decode("z7paNL19xttacUY")?.data // => b"yes mani !"
```

違い: identity・base45・base256emoji はない。

### multihash

`playground.multibase` · #2519 · ハッシュの種類と長さを前に付けた形式。

```blood
let m = playground.multibase.Multihash { code: 0x12, digest: b"abcd".to_vec() }
playground.multibase.Multihash.from_bytes(m.to_bytes())?.code // => 0x12
```

### unsigned-varint

`playground.multibase` · #2156 · 7 ビットずつの可変長の数。

```blood
let out: Vec<u8> = []
playground.multibase.push_varint(mut out, 300)
playground.multibase.read_varint(out)? // => (300, 2)
```

### base62

`playground.multibase` · #2806 · 英数字だけで数を短く書く。

```blood
playground.multibase.base62(1000) // => "G8"
playground.multibase.from_base62("G8")? // => 1000
```

違い: `u64` まで(実物は `u128`)。

### z85

`playground.z85` · #2726 · ZeroMQ の Base85。

```blood
playground.z85.encode([0x86u8, 0x4F, 0xD2, 0x6F, 0xB5, 0x59, 0xF7, 0x5B]) // => "HelloWorld"
```

### quoted_printable

`playground.quoted_printable` · #1598 · メール本文の符号。

```blood
playground.quoted_printable.encode("café = 1") // => "caf=C3=A9 =3D 1"
```

### email-encoding

`playground.mail_word` · #1948 · メールの見出しに日本語などを入れる(RFC 2047)。

```blood
let word = playground.mail_word.encode("日本語")
playground.mail_word.decode(word) // => "日本語"
playground.mail_word.encode("plain") // => "plain"
```
