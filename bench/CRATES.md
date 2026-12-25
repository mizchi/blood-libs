# Speed of the ports against the original crates

`just crates-bench` gives [the ports of Rust crates](../CRATES.md) and the crates themselves the same input. It checks that both return the same output, and measures them in turns in one process. It fails if any output differs. Blood and Rust are required.

```sh
just crates-bench              # everything; the first run compiles for several minutes
just crates-bench css bzip2    # only these packages
just crates-bench css.parse    # only this scene
just crates-bench --write      # measure everything and rewrite the table below
```

`--samples` and `--rounds` set how much is measured. The measurements are saved in `dist/crates/bench.json`.

## Results

Intel Xeon 2.80 GHz (a virtual machine with 4 cores), Ubuntu 24.04, Blood 0.0.23, Rust 1.97.0. Times are for one pass over the input. "Ratio" is the time of the original divided by the time of the port: **above 1 the port is faster, below 1 it is slower**.

<!-- results -->
201 scenes from 132 packages. The port is more than 1.1 times as fast in 60, about the same in 26, and slower in 115, of which 24 are more than 5 times slower. The median ratio is 0.79.

| Package and scene | What is measured | Original | Its time | Port | Ratio |
| --- | --- | --- | ---: | ---: | ---: |
| [`aes`](../pkgs/aes) `ctr` | AES-128-CTR of 64 KiB | `aes` 0.9.4 | 12.6 µs | 12.7 ms | 0.0010 |
| [`approx`](../pkgs/approx) `near` | Compare 5,000 pairs | `approx` 0.5.1 | 14.1 µs | 34.2 µs | 0.41 |
| [`atlas`](../pkgs/atlas) `allocate` | Place 500 rectangles in 1024 x 1024 | `etagere` 0.3.1 | 19.3 µs | 68.8 µs | 0.28 |
| [`bech32`](../pkgs/bech32) `decode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 103 µs | 109 µs | 0.95 |
| [`bech32`](../pkgs/bech32) `encode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 75.1 µs | 184 µs | 0.41 |
| [`bidi`](../pkgs/bidi) `levels` | 64 KiB of Hebrew, Arabic and English | `unicode-bidi` 0.3.18 | 3.18 ms | 1.88 ms | 1.69 |
| [`bimap`](../pkgs/bimap) `insert` | Insert 5,000 pairs, look each up both ways | `bimap` 0.6.3 | 1.17 ms | 155 µs | 7.55 |
| [`bincode`](../pkgs/bincode) `postcard` | Write 1,000 records | `postcard` 1.2.0 | 47.3 µs | 62.0 µs | 0.76 |
| [`bincode`](../pkgs/bincode) `read` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 112 µs | 107 µs | 1.05 |
| [`bincode`](../pkgs/bincode) `write` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 29.1 µs | 64.2 µs | 0.45 |
| [`bip39`](../pkgs/bip39) `encode` | 200 phrases of 24 words | `bip39` 3.0.0 | 168 µs | 4.62 ms | 0.04 |
| [`bip39`](../pkgs/bip39) `seed` | One seed, 2,048 rounds of HMAC-SHA-512 | `bip39` 3.0.0 | 1.32 ms | 1.10 ms | 1.21 |
| [`blowfish`](../pkgs/blowfish) `bcrypt` | bcrypt with cost 5 | `bcrypt` 0.19.3 | 2.13 ms | 2.25 ms | 0.95 |
| [`blowfish`](../pkgs/blowfish) `cbc` | Blowfish-CBC of 64 KiB | `blowfish` 0.10.0 | 592 µs | 637 µs | 0.93 |
| [`bm25`](../pkgs/bm25) `search` | 20 searches among 300 documents | `bm25` 2.3.2 | 2.86 ms | 916 µs | 3.12 |
| [`borsh`](../pkgs/borsh) `read` | 1,000 records | `borsh` 1.9.0 | 107 µs | 58.8 µs | 1.83 |
| [`borsh`](../pkgs/borsh) `write` | 1,000 records | `borsh` 1.9.0 | 12.8 µs | 40.0 µs | 0.32 |
| [`bs58`](../pkgs/bs58) `decode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 93.2 µs | 33.4 µs | 2.79 |
| [`bs58`](../pkgs/bs58) `encode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 222 µs | 123 µs | 1.80 |
| [`bson`](../pkgs/bson) `decode` | 300 records | `bson` 3.1.0 | 653 µs | 335 µs | 1.95 |
| [`bson`](../pkgs/bson) `encode` | 300 records | `bson` 3.1.0 | 64.8 µs | 157 µs | 0.41 |
| [`bzip2`](../pkgs/bzip2) `compress` | 128 KiB of English text, level 9 | `bzip2` 0.6.1 | 9.19 ms | 10.1 ms | 0.91 |
| [`bzip2`](../pkgs/bzip2) `decompress` | 128 KiB of English text | `bzip2` 0.6.1 | 2.47 ms | 2.73 ms | 0.91 |
| [`caseless`](../pkgs/caseless) `compatibility` | Compare 8 KiB with its upper case | `caseless` 0.2.2 | 714 µs | 819 µs | 0.87 |
| [`caseless`](../pkgs/caseless) `fold` | 64 KiB in many scripts | `caseless` 0.2.2 | 703 µs | 1.06 ms | 0.66 |
| [`cassowary`](../pkgs/cassowary) `layout` | A row of 30 boxes, resized 20 times | `cassowary` 0.3.0 | 1.41 ms | 591 µs | 2.39 |
| [`cesu8`](../pkgs/cesu8) `decode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 136 µs | 150 µs | 0.91 |
| [`cesu8`](../pkgs/cesu8) `encode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 159 µs | 90.5 µs | 1.75 |
| [`cfb`](../pkgs/cfb) `read` | 40 streams, 105 KiB | `cfb` 0.17.0 | 85.3 µs | 48.5 µs | 1.76 |
| [`cipher`](../pkgs/cipher) `cbc_decrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 25.4 µs | 18.3 ms | 0.0014 |
| [`cipher`](../pkgs/cipher) `cbc_encrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 63.7 µs | 17.7 ms | 0.0036 |
| [`cipher`](../pkgs/cipher) `ccm` | AES-128-CCM of 64 KiB | `ccm` 0.6.1 | 64.9 µs | 25.4 ms | 0.0026 |
| [`cipher`](../pkgs/cipher) `cmac` | AES-128-CMAC of 64 KiB | `cmac` 0.8.0 | 42.2 µs | 12.6 ms | 0.0034 |
| [`cipher`](../pkgs/cipher) `key_wrap` | Wrap 200 keys of 32 bytes | `aes-kw` 0.3.1 | 86.3 µs | 14.8 ms | 0.0058 |
| [`cityhash`](../pkgs/cityhash) `128` | 64 KiB, version 1.1.0 | `cityhash-rs` 1.0.1 | 4.50 µs | 5.88 µs | 0.76 |
| [`cobs`](../pkgs/cobs) `decode` | 64 KiB | `cobs` 0.5.1 | 83.4 µs | 42.3 µs | 1.97 |
| [`cobs`](../pkgs/cobs) `encode` | 64 KiB | `cobs` 0.5.1 | 63.2 µs | 126 µs | 0.50 |
| [`color_quant`](../pkgs/color_quant) `learn` | 256 colours for 128 x 128 pixels | `color_quant` 1.1.0 | 1.29 ms | 1.07 ms | 1.21 |
| [`complex`](../pkgs/complex) `arithmetic` | 10,000 steps of z * w + c, then a division | `num-complex` 0.4.6 | 116 µs | 120 µs | 0.97 |
| [`complex`](../pkgs/complex) `exp` | exp and ln of 1,000 numbers | `num-complex` 0.4.6 | 63.0 µs | 111 µs | 0.57 |
| [`crc`](../pkgs/crc) `16` | CRC-16/XMODEM of 64 KiB | `crc` 3.4.0 | 180 µs | 165 µs | 1.09 |
| [`crc`](../pkgs/crc) `32` | CRC-32/ISO-HDLC of 64 KiB | `crc` 3.4.0 | 160 µs | 162 µs | 0.99 |
| [`css`](../pkgs/css) `parse` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.47 ms | 6.06 ms | 0.24 |
| [`css`](../pkgs/css) `tokenize` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.23 ms | 3.00 ms | 0.41 |
| [`cvss`](../pkgs/cvss) `score` | 500 vectors | `cvss` 3.0.0 | 312 µs | 1.28 ms | 0.24 |
| [`data_url`](../pkgs/data_url) `parse` | 64 KiB in base64 | `data-url` 0.3.2 | 159 µs | 835 µs | 0.19 |
| [`ddsketch`](../pkgs/ddsketch) `add` | Add 10,000 numbers, read 4 quantiles | `sketches-ddsketch` 0.4.2 | 99.8 µs | 185 µs | 0.54 |
| [`demangle`](../pkgs/demangle) `demangle` | 1,000 symbols, old and new | `rustc-demangle` 0.1.28 | 470 µs | 530 µs | 0.89 |
| [`des`](../pkgs/des) `triple_cbc` | 3DES-CBC of 16 KiB | `des` 0.9.0 | 1.75 ms | 1.24 ms | 1.42 |
| [`deunicode`](../pkgs/deunicode) `ascii` | 64 KiB in many scripts | `deunicode` 1.6.2 | 306 µs | 667 µs | 0.46 |
| [`diagnostic`](../pkgs/diagnostic) `render` | One error with 3 labels in 40 lines | `annotate-snippets` 0.12.18 | 6.12 µs | 22.5 µs | 0.27 |
| [`distr`](../pkgs/distr) `gamma` | 10,000 numbers | `rand_distr` 0.6.0 | 60.3 µs | 74.6 µs | 0.81 |
| [`distr`](../pkgs/distr) `normal` | 10,000 numbers | `rand_distr` 0.6.0 | 28.7 µs | 51.1 µs | 0.56 |
| [`email`](../pkgs/email) `parse` | 1,000 addresses | `email_address` 0.2.10 | 364 µs | 462 µs | 0.79 |
| [`encoding`](../pkgs/encoding) `latin_decode` | 64 KiB of windows-1252 | `encoding_rs` 0.8.44 | 23.2 µs | 248 µs | 0.09 |
| [`encoding`](../pkgs/encoding) `sjis_decode` | 48 KiB of Japanese in Shift_JIS | `encoding_rs` 0.8.44 | 147 µs | 296 µs | 0.50 |
| [`encoding`](../pkgs/encoding) `sjis_encode` | 64 KiB of Japanese to Shift_JIS | `encoding_rs` 0.8.44 | 972 µs | 244 µs | 3.99 |
| [`fax`](../pkgs/fax) `decode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 953 µs | 3.86 ms | 0.25 |
| [`fax`](../pkgs/fax) `encode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 1.01 ms | 1.49 ms | 0.68 |
| [`gcm_siv`](../pkgs/gcm_siv) `seal` | AES-256-GCM-SIV of 64 KiB | `aes-gcm-siv` 0.12.1 | 24.1 µs | 18.5 ms | 0.0013 |
| [`graphql`](../pkgs/graphql) `parse` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 1.43 ms | 475 µs | 3.01 |
| [`graphql`](../pkgs/graphql) `print` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 41.6 µs | 88.1 µs | 0.47 |
| [`half`](../pkgs/half) `from_f32` | 10,000 numbers to binary16 | `half` 2.7.1 | 12.3 µs | 39.6 µs | 0.31 |
| [`half`](../pkgs/half) `to_f32` | 10,000 numbers from binary16 | `half` 2.7.1 | 20.0 µs | 20.9 µs | 0.95 |
| [`handlebars`](../pkgs/handlebars) `render` | A table of 200 rows | `handlebars` 6.4.4 | 266 µs | 102 µs | 2.61 |
| [`hdr`](../pkgs/hdr) `encode` | Write a histogram of 10,000 values | `hdrhistogram` 7.6.0 | 6.55 µs | 4.89 µs | 1.34 |
| [`hdr`](../pkgs/hdr) `record` | Record 10,000 values, read 4 quantiles | `hdrhistogram` 7.6.0 | 47.2 µs | 32.5 µs | 1.45 |
| [`heck`](../pkgs/heck) `camel` | 1,000 names to UpperCamelCase | `heck` 0.5.0 | 530 µs | 562 µs | 0.94 |
| [`heck`](../pkgs/heck) `snake` | 1,000 names to snake_case | `heck` 0.5.0 | 550 µs | 562 µs | 0.98 |
| [`html`](../pkgs/html) `parse` | A page of 40 KiB | `html5ever` 0.39.0 | 1.03 ms | 514 µs | 2.00 |
| [`http_auth`](../pkgs/http_auth) `parse` | 500 headers | `http-auth` 0.1.10 | 1.06 ms | 473 µs | 2.23 |
| [`http_range`](../pkgs/http_range) `parse` | 1,000 headers | `http-range-header` 0.4.2 | 143 µs | 151 µs | 0.95 |
| [`humantime`](../pkgs/humantime) `format` | 1,000 durations | `humantime` 2.4.0 | 357 µs | 263 µs | 1.35 |
| [`humantime`](../pkgs/humantime) `parse` | 1,000 durations | `humantime` 2.4.0 | 86.7 µs | 310 µs | 0.28 |
| [`inflector`](../pkgs/inflector) `plural` | 1,000 words | `Inflector` 0.11.4 | 1.31 ms | 1.69 ms | 0.77 |
| [`inflector`](../pkgs/inflector) `table_case` | 1,000 names | `Inflector` 0.11.4 | 1.60 ms | 2.38 ms | 0.67 |
| [`ini`](../pkgs/ini) `parse` | 2,000 entries in 100 sections | `rust-ini` 0.21.3 | 1.01 ms | 429 µs | 2.34 |
| [`interner`](../pkgs/interner) `intern` | 10,000 words, 1,000 of them different | `string-interner` 0.20.0 | 160 µs | 402 µs | 0.40 |
| [`iri`](../pkgs/iri) `parse` | 500 addresses, normalized | `iri-string` 0.7.16 | 373 µs | 1.03 ms | 0.36 |
| [`iso8601`](../pkgs/iso8601) `parse` | 1,000 moments | `ixdtf` 0.6.7 | 43.8 µs | 69.9 µs | 0.63 |
| [`itertools`](../pkgs/itertools) `combinations` | 4 out of 24 items, 10,626 combinations | `itertools` 0.14.0 | 171 µs | 105 µs | 1.63 |
| [`itertools`](../pkgs/itertools) `kmerge` | Merge 64 sorted lists of 128 numbers | `itertools` 0.14.0 | 211 µs | 492 µs | 0.43 |
| [`itertools`](../pkgs/itertools) `unique` | Unique values of 10,000 numbers | `itertools` 0.14.0 | 256 µs | 129 µs | 1.99 |
| [`js_number`](../pkgs/js_number) `format` | 10,000 numbers | `ryu-js` 1.0.4 | 711 µs | 2.96 ms | 0.24 |
| [`json5`](../pkgs/json5) `parse` | 90 KiB with comments | `json5` 1.3.8 | 756 µs | 583 µs | 1.30 |
| [`json5`](../pkgs/json5) `print` | 300 records | `json5` 1.3.8 | 680 µs | 224 µs | 3.03 |
| [`json_canonical`](../pkgs/json_canonical) `print` | 300 records | `serde_json_canonicalizer` 0.4.1 | 813 µs | 254 µs | 3.20 |
| [`json_comments`](../pkgs/json_comments) `strip` | 90 KiB with comments | `json-strip-comments` 3.1.3 | 95.7 µs | 122 µs | 0.79 |
| [`json_patch`](../pkgs/json_patch) `apply` | 600 changes to 200 records | `json-patch` 4.2.0 | 349 µs | 292 µs | 1.19 |
| [`json_patch`](../pkgs/json_patch) `merge` | One object of 200 members onto another | `json-patch` 4.2.0 | 54.5 µs | 333 µs | 0.16 |
| [`json_schema`](../pkgs/json_schema) `accepts` | 300 records | `jsonschema` 0.46.10 | 58.4 µs | 268 µs | 0.22 |
| [`jsonpath`](../pkgs/jsonpath) `query` | Three queries on 300 records | `jsonpath-rust` 1.0.13 | 622 µs | 114 µs | 5.48 |
| [`lab`](../pkgs/lab) `ciede2000` | 1,000 pairs of colours | `deltae` 0.3.2 | 201 µs | 327 µs | 0.62 |
| [`langid`](../pkgs/langid) `parse` | Parse and maximise 1,000 tags | `unic-langid` 0.9.6 | 119 µs | 440 µs | 0.27 |
| [`linebreak`](../pkgs/linebreak) `find` | 64 KiB of English text | `icu_segmenter` 2.4.0 | 871 µs | 1.48 ms | 0.59 |
| [`linkify`](../pkgs/linkify) `links` | 70 KiB of text with 300 links | `linkify` 0.12.0 | 34.5 µs | 117 µs | 0.29 |
| [`lzw`](../pkgs/lzw) `decode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 207 µs | 183 µs | 1.13 |
| [`lzw`](../pkgs/lzw) `encode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 1.17 ms | 607 µs | 1.93 |
| [`mail`](../pkgs/mail) `parse` | Text and an attachment, 100 KiB | `mailparse` 0.19.0 | 162 µs | 659 µs | 0.25 |
| [`mail_word`](../pkgs/mail_word) `encode` | 500 subjects in many scripts | `email-encoding` 0.4.4 | 124 µs | 99.6 µs | 1.24 |
| [`maxminddb`](../pkgs/maxminddb) `lookup` | 1,000 addresses, 200 networks | `maxminddb` 0.34.1 | 89.5 µs | 288 µs | 0.31 |
| [`multibase`](../pkgs/multibase) `base32` | Encode 64 KiB | `multibase` 0.9.3 | 43.2 µs | 335 µs | 0.13 |
| [`multibase`](../pkgs/multibase) `base32_decode` | Decode 102 KiB of text | `multibase` 0.9.3 | 42.3 µs | 553 µs | 0.08 |
| [`multibase`](../pkgs/multibase) `base62` | 1,000 numbers | `base62` 2.3.0 | 30.3 µs | 123 µs | 0.25 |
| [`multibase`](../pkgs/multibase) `varint` | Write and read 10,000 numbers | `unsigned-varint` 0.8.0 | 112 µs | 75.6 µs | 1.48 |
| [`multipart`](../pkgs/multipart) `parse` | 10 files, 64 KiB in all | `multer` 3.1.0 | 17.1 µs | 10.4 µs | 1.64 |
| [`murmur3`](../pkgs/murmur3) `128` | 64 KiB | `murmur3` 0.6.1 | 10.9 µs | 11.2 µs | 0.97 |
| [`murmur3`](../pkgs/murmur3) `32` | 64 KiB | `murmur3` 0.6.1 | 23.0 µs | 22.7 µs | 1.01 |
| [`nanoid`](../pkgs/nanoid) `generate` | 1,000 identifiers of 21 letters | `nanoid` 0.5.0 | 50.0 µs | 295 µs | 0.17 |
| [`natord`](../pkgs/natord) `sort` | Sort 1,000 file names | `natord` 1.0.9 | 498 µs | 1.48 ms | 0.34 |
| [`ndarray`](../pkgs/ndarray) `dot` | Multiply 64 x 64 matrices | `ndarray` 0.17.2 | 15.7 µs | 323 µs | 0.05 |
| [`ndarray`](../pkgs/ndarray) `fold_axis` | Sum the columns of a 256 x 256 array | `ndarray` 0.17.2 | 8.87 µs | 49.9 µs | 0.18 |
| [`nested_query`](../pkgs/nested_query) `parse` | 200 queries | `serde_qs` 1.1.3 | 466 µs | 743 µs | 0.63 |
| [`normalization`](../pkgs/normalization) `nfc` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 859 µs | 392 µs | 2.19 |
| [`normalization`](../pkgs/normalization) `nfd` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 605 µs | 369 µs | 1.64 |
| [`normalization`](../pkgs/normalization) `nfkc_ascii` | 64 KiB of ASCII text | `unicode-normalization` 0.1.26 | 954 µs | 102 µs | 9.38 |
| [`num_format`](../pkgs/num_format) `integer` | 2,000 numbers | `num-format` 0.4.4 | 103 µs | 388 µs | 0.27 |
| [`ogg`](../pkgs/ogg) `read` | 200 packets, 120 KiB | `ogg` 0.9.2 | 328 µs | 333 µs | 0.99 |
| [`ogg`](../pkgs/ogg) `write` | 200 packets, 120 KiB | `ogg` 0.9.2 | 326 µs | 320 µs | 1.02 |
| [`otp`](../pkgs/otp) `totp` | 500 codes with SHA-1 | `totp-rs` 6.0.0 | 271 µs | 195 µs | 1.39 |
| [`plist`](../pkgs/plist) `parse_binary` | 300 records | `plist` 1.11.0 | 704 µs | 836 µs | 0.84 |
| [`plist`](../pkgs/plist) `parse_xml` | 300 records | `plist` 1.11.0 | 1.65 ms | 2.02 ms | 0.82 |
| [`plist`](../pkgs/plist) `write_binary` | 300 records | `plist` 1.11.0 | 463 µs | 939 µs | 0.49 |
| [`pretty`](../pkgs/pretty) `render` | Nested calls, 100 columns | `pretty` 0.12.5 | 4.52 ms | 7.07 ms | 0.64 |
| [`pretty_hex`](../pkgs/pretty_hex) `dump` | 16 KiB | `pretty-hex` 0.5.2 | 541 µs | 335 µs | 1.61 |
| [`primes`](../pkgs/primes) `is_prime` | 1,000 odd numbers of 56 bits | `primal-check` 0.3.4 | 665 µs | 196 µs | 3.40 |
| [`priority_queue`](../pkgs/priority_queue) `push_pop` | Push 5,000 items, raise each, pop them all | `priority-queue` 2.7.0 | 1.01 ms | 1.02 ms | 0.99 |
| [`public_suffix`](../pkgs/public_suffix) `domain` | 1,000 names | `publicsuffix` 2.3.0 | 73.0 µs | 184 µs | 0.40 |
| [`public_suffix`](../pkgs/public_suffix) `parse` | 1,700 rules | `publicsuffix` 2.3.0 | 728 µs | 443 µs | 1.64 |
| [`quoted_printable`](../pkgs/quoted_printable) `decode` | 64 KiB of UTF-8 text, encoded | `quoted_printable` 0.5.2 | 456 µs | 265 µs | 1.72 |
| [`quoted_printable`](../pkgs/quoted_printable) `encode` | 64 KiB of UTF-8 text | `quoted_printable` 0.5.2 | 451 µs | 653 µs | 0.69 |
| [`rangemap`](../pkgs/rangemap) `insert` | Insert 2,000 ranges, look up 2,000 keys | `rangemap` 1.10.0 | 761 µs | 897 µs | 0.85 |
| [`resolv_conf`](../pkgs/resolv_conf) `parse` | One file of 12 lines | `resolv-conf` 0.7.6 | 1.02 µs | 1.46 µs | 0.70 |
| [`ripemd`](../pkgs/ripemd) `hash` | RIPEMD-160 of 64 KiB | `ripemd` 0.2.0 | 255 µs | 365 µs | 0.70 |
| [`rlp`](../pkgs/rlp) `decode` | 500 lists of 9 values | `rlp` 0.6.1 | 363 µs | 285 µs | 1.28 |
| [`rlp`](../pkgs/rlp) `encode` | 500 lists of 9 values | `rlp` 0.6.1 | 122 µs | 158 µs | 0.77 |
| [`rng`](../pkgs/rng) `pcg64` | 10,000 numbers | `rand_pcg` 0.10.3 | 19.4 µs | 21.2 µs | 0.92 |
| [`rng`](../pkgs/rng) `xoshiro256` | 10,000 numbers | `rand_xoshiro` 0.8.2 | 14.1 µs | 14.3 µs | 0.99 |
| [`robust`](../pkgs/robust) `orient2d` | 10,000 triangles, half of them almost flat | `robust` 1.2.0 | 156 µs | 1.12 ms | 0.14 |
| [`roff`](../pkgs/roff) `render` | 2,000 pieces of text | `roff` 1.1.1 | 373 µs | 71.4 µs | 5.23 |
| [`ron`](../pkgs/ron) `parse` | 300 records | `ron` 0.12.3 | 1.62 ms | 6.72 ms | 0.24 |
| [`ron`](../pkgs/ron) `print` | 300 records | `ron` 0.12.3 | 603 µs | 285 µs | 2.12 |
| [`rope`](../pkgs/rope) `edit` | 1,000 insertions and removals in 64 KiB | `ropey` 1.6.1 | 238 µs | 33.1 ms | 0.0072 |
| [`rope`](../pkgs/rope) `lines` | Read 500 lines and their positions in 64 KiB | `ropey` 1.6.1 | 243 µs | 3.73 ms | 0.07 |
| [`rtree`](../pkgs/rtree) `bulk` | Build a tree of 5,000 points | `rstar` 0.14.0 | 700 µs | 1.82 ms | 0.39 |
| [`rtree`](../pkgs/rtree) `insert` | Insert 1,000 points one by one | `rstar` 0.14.0 | 662 µs | 8.10 ms | 0.08 |
| [`rtree`](../pkgs/rtree) `search` | 200 rectangles and 200 nearest points among 5,000 | `rstar` 0.14.0 | 296 µs | 672 µs | 0.44 |
| [`salsa20`](../pkgs/salsa20) `secretbox` | XSalsa20-Poly1305 of 64 KiB | `crypto_secretbox` 0.1.1 | 138 µs | 245 µs | 0.56 |
| [`salsa20`](../pkgs/salsa20) `stream` | 64 KiB | `salsa20` 0.11.0 | 117 µs | 187 µs | 0.62 |
| [`scale`](../pkgs/scale) `read` | 1,000 records | `parity-scale-codec` 3.8.0 | 183 µs | 157 µs | 1.16 |
| [`scale`](../pkgs/scale) `write` | 1,000 records | `parity-scale-codec` 3.8.0 | 73.2 µs | 68.1 µs | 1.07 |
| [`seahash`](../pkgs/seahash) `hash` | 64 KiB | `seahash` 4.1.0 | 17.7 µs | 17.8 µs | 0.99 |
| [`security`](../pkgs/security) `level` | 500 names | `unicode-security` 0.1.3 | 140 µs | 147 µs | 0.95 |
| [`security`](../pkgs/security) `skeleton` | 32 KiB in many scripts | `unicode-security` 0.1.3 | 1.19 ms | 652 µs | 1.83 |
| [`segmentation`](../pkgs/segmentation) `sentences` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 643 µs | 765 µs | 0.84 |
| [`segmentation`](../pkgs/segmentation) `words` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 739 µs | 2.03 ms | 0.36 |
| [`segmentation`](../pkgs/segmentation) `words_ascii` | 64 KiB of ASCII text | `unicode-segmentation` 1.14.0 | 337 µs | 1.57 ms | 0.22 |
| [`selectors`](../pkgs/selectors) `select` | Four selectors on a page of 40 KiB | `scraper` 0.27.0 | 119 µs | 160 µs | 0.74 |
| [`shellexpand`](../pkgs/shellexpand) `expand` | 500 paths | `shellexpand` 3.1.2 | 77.2 µs | 64.5 µs | 1.20 |
| [`shlex`](../pkgs/shlex) `join` | Quote and join 1,000 words | `shlex` 1.3.0 | 98.9 µs | 156 µs | 0.63 |
| [`shlex`](../pkgs/shlex) `split` | Split 1,000 quoted words | `shlex` 1.3.0 | 108 µs | 71.5 µs | 1.51 |
| [`slug`](../pkgs/slug) `slugify` | Titles in many scripts, 32 KiB in all | `slug` 0.1.6 | 137 µs | 436 µs | 0.31 |
| [`smallvec`](../pkgs/smallvec) `push` | Fill 2,000 lists of 4 numbers without the heap | `smallvec` 1.16.7 | 18.4 µs | 25.0 µs | 0.74 |
| [`smallvec`](../pkgs/smallvec) `spill` | Fill 1,000 lists of 8 numbers, 4 of them without the heap | `smallvec` 1.16.7 | 31.4 µs | 38.7 µs | 0.81 |
| [`smawk`](../pkgs/smawk) `online` | Online column minima of 2,000 columns | `smawk` 0.3.3 | 89.9 µs | 134 µs | 0.67 |
| [`sourcemap`](../pkgs/sourcemap) `lookup` | 1,000 places among 3,000 mappings | `sourcemap` 9.3.2 | 47.3 µs | 65.5 µs | 0.72 |
| [`sourcemap`](../pkgs/sourcemap) `parse` | 3,000 mappings | `sourcemap` 9.3.2 | 166 µs | 160 µs | 1.04 |
| [`spdx`](../pkgs/spdx) `allows` | Parse and decide 500 expressions | `spdx` 0.13.8 | 213 µs | 682 µs | 0.31 |
| [`stats`](../pkgs/stats) `gamma_p` | 1,000 values | `statrs` 0.19.1 | 127 µs | 161 µs | 0.79 |
| [`stats`](../pkgs/stats) `normal_cdf` | 2,000 values | `statrs` 0.19.1 | 25.9 µs | 115 µs | 0.23 |
| [`stats`](../pkgs/stats) `student_quantile` | 200 values | `statrs` 0.19.1 | 177 µs | 727 µs | 0.24 |
| [`stemmer`](../pkgs/stemmer) `english` | 5,000 words | `rust-stemmers` 1.2.0 | 1.14 ms | 8.41 ms | 0.14 |
| [`stringprep`](../pkgs/stringprep) `saslprep` | 1,000 names in many scripts | `stringprep` 0.1.5 | 173 µs | 148 µs | 1.17 |
| [`strsim`](../pkgs/strsim) `damerau` | Damerau-Levenshtein, 200 pairs of names | `strsim` 0.11.1 | 492 µs | 1.25 ms | 0.39 |
| [`strsim`](../pkgs/strsim) `jaro_winkler` | 200 pairs of names | `strsim` 0.11.1 | 169 µs | 208 µs | 0.81 |
| [`strsim`](../pkgs/strsim) `levenshtein` | 200 pairs of names | `strsim` 0.11.1 | 166 µs | 170 µs | 0.98 |
| [`structured_fields`](../pkgs/structured_fields) `dictionary` | 500 headers | `sfv` 0.17.0 | 915 µs | 638 µs | 1.43 |
| [`terminfo`](../pkgs/terminfo) `expand` | Move the cursor 200 times, set 200 colours | `terminfo` 0.9.0 | 149 µs | 173 µs | 0.86 |
| [`terminfo`](../pkgs/terminfo) `parse` | One entry with 133 strings | `terminfo` 0.9.0 | 27.8 µs | 10.7 µs | 2.59 |
| [`textwrap`](../pkgs/textwrap) `first_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 942 µs | 967 µs | 0.97 |
| [`textwrap`](../pkgs/textwrap) `optimal_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 3.02 ms | 2.90 ms | 1.04 |
| [`tiff`](../pkgs/tiff) `read` | 200 x 200 pixels in RGB, LZW | `tiff` 0.11.3 | 856 µs | 1.13 ms | 0.76 |
| [`tinytemplate`](../pkgs/tinytemplate) `render` | A table of 200 rows | `tinytemplate` 1.2.1 | 86.7 µs | 77.7 µs | 1.12 |
| [`tree`](../pkgs/tree) `show` | 1,000 nodes | `termtree` 1.0.0 | 51.6 µs | 68.7 µs | 0.75 |
| [`truncate`](../pkgs/truncate) `end` | 1,000 names to 12 columns | `unicode-truncate` 2.0.1 | 89.0 µs | 71.8 µs | 1.24 |
| [`ttf`](../pkgs/ttf) `outline` | Outlines of 200 characters | `ttf-parser` 0.25.1 | 107 µs | 252 µs | 0.42 |
| [`twofish`](../pkgs/twofish) `cbc` | Twofish-256-CBC of 64 KiB | `twofish` 0.8.0 | 29.9 ms | 511 µs | 58.62 |
| [`ucd`](../pkgs/ucd) `identifiers` | Which characters of 64 KiB can start or continue a name | `unicode-ident` 1.0.27 | 153 µs | 278 µs | 0.55 |
| [`ucd`](../pkgs/ucd) `script` | The script of each character in 64 KiB | `unicode-script` 0.5.9 | 1.10 ms | 212 µs | 5.20 |
| [`ulid`](../pkgs/ulid) `format` | 1,000 identifiers | `ulid` 3.0.0 | 39.5 µs | 340 µs | 0.12 |
| [`ulid`](../pkgs/ulid) `parse` | 1,000 identifiers | `ulid` 3.0.0 | 17.2 µs | 42.6 µs | 0.40 |
| [`unescaper`](../pkgs/unescaper) `unescape` | 64 KiB with an escape in most sentences | `unescaper` 0.2.0 | 350 µs | 84.6 µs | 4.14 |
| [`union_find`](../pkgs/union_find) `union` | 10,000 unions of 10,000 keys, then find each | `ena` 0.14.4 | 347 µs | 305 µs | 1.14 |
| [`unit_prefix`](../pkgs/unit_prefix) `decimal` | 10,000 numbers | `unit-prefix` 0.5.2 | 89.1 µs | 83.5 µs | 1.07 |
| [`version`](../pkgs/version) `compare` | 1,000 pairs | `version-compare` 0.2.2 | 152 µs | 284 µs | 0.54 |
| [`wildmatch`](../pkgs/wildmatch) `matches` | Two patterns against 1,000 names | `wildmatch` 2.7.0 | 120 µs | 567 µs | 0.21 |
| [`winnow`](../pkgs/winnow) `sum` | Evaluate 16 KiB of nested sums | `winnow` 1.0.5 | 84.5 µs | 1.29 ms | 0.07 |
| [`y4m`](../pkgs/y4m) `copy` | Read and write 20 frames of 160 x 120 | `y4m` 0.8.0 | 66.3 µs | 56.1 µs | 1.18 |
| [`z85`](../pkgs/z85) `decode` | 80 KiB of text | `z85` 3.0.7 | 75.0 µs | 754 µs | 0.10 |
| [`z85`](../pkgs/z85) `encode` | 64 KiB | `z85` 3.0.7 | 85.7 µs | 403 µs | 0.21 |
| [`zopfli`](../pkgs/zopfli) `deflate` | 8 KiB of text, 5 iterations | `zopfli` 0.8.4 | 20.8 ms | 32.9 ms | 0.63 |
<!-- /results -->

## Why the slowest ones are slow

The instructions each function executes were counted with Valgrind, and the code was read.

**Copying the rest of the input again and again.** In these, the time grows with the square of the length of the input. With 4 times the input, `winnow.sum` took 25 times as long and `segmentation.words` 11 times.

| Port | Where | Copying, share of instructions |
| --- | --- | ---: |
| `ron` `parse` | `std.bytes.of_str(text)` copies the whole text for each string it reads | 95% |
| `winnow` `sum` | `for c in i.src[i.at..].chars()` | 89% |
| `segmentation` `words`, `words_ascii` | `for c in s[at..].chars()` | 65%, 68% |

The loop looks as if it borrowed the slice, but in Blood 0.0.23 it copies it. Giving the slice a name first avoids the copy. Reading 1 character at each of 1,000 places in 64 KiB took 1.7 ms with the first form and 2.6 µs with the second:

```blood
for c in s[at..].chars() { … }

let rest: view str = s[at..]
for c in rest.chars() { … }
```

**Copying a table for each lookup.** `fax` `decode` picks one of two tables with `(if black { d.black } else { d.white })[i]`. This copies all 4,096 entries for each code, and is 93% of the instructions.

**Preparing the same thing for every call.** `bip39` `encode` splits the list of 2,048 words again for each phrase. `stemmer` splits its lists of endings again for each word. `robust` allocates several arrays for each exact calculation.

**Counting one character at a time.** `rope` keeps text in pieces of up to 1,024 bytes. After every edit, and to find a position within a piece, it goes through the piece one character at a time to count characters, UTF-16 units and line ends. In `rope.lines` this is 99% of the instructions.

**Not using special instructions, on purpose.** `aes` computes its substitution instead of looking it up in a table, so that the time does not depend on the key. The crate uses the AES instructions of the processor. Everything built on `aes` (`cipher`, `gcm_siv`) has the same gap.

**Writing one byte or one character at a time.** `z85`, `multibase`, `ulid`, `nanoid`, `num_format`, `js_number` and `encoding` `latin_decode` add to the output one character or a few bits at a time. `ndarray` goes through its arrays one element at a time, and the crate uses SIMD for products of matrices.

## Why some are faster

- `twofish` first prepares tables that depend on the key. The crate computes every byte again.
- `bimap` in Rust uses the maps of the standard library, whose SipHash resists chosen keys but is slow for small numbers.
- A port often does less than the crate. The READMEs of the ports say how they differ. Read a high ratio as "fast enough", not as "better".

## How much the version and the options matter

The ports were measured with Blood 0.0.22 as well. Their times changed by less than 5% in 158 of the 201 scenes, but 6 took more than 1.5 times as long with 0.0.23, and 4 less than two thirds of the time. One of these 4, `ndarray` `fold_axis`, had to be rewritten for 0.0.23. Blood compiles a program as many object files, and a small function that ends up in another file than its caller is no longer inlined. That split can differ between versions. `--lto thin` inlines across the files, and brings back 4 of the 6:

| Port | 0.0.22 | 0.0.23 | 0.0.23 with `--lto thin` |
| --- | ---: | ---: | ---: |
| `approx` `near` | 14.1 µs | 33.8 µs | 13.7 µs |
| `rtree` `insert` | 4.87 ms | 8.15 ms | 5.14 ms |
| `borsh` `write` | 24.8 µs | 40.1 µs | 23.5 µs |
| `itertools` `combinations` | 68.7 µs | 106 µs | 72.4 µs |
| `shlex` `join` | 94.5 µs | 155 µs | 138 µs |
| `sourcemap` `lookup` | 39.1 µs | 65.3 µs | 68.0 µs |

It is not faster everywhere. The median of all scenes stayed the same, 43 became more than 1.1 times as fast and 26 more than 1.1 times slower. `ndarray` `fold_axis`, `half` `from_f32` and `rng` `xoshiro256` took more than twice as long. The table above is without it, as that is what `--release` does. Read a ratio near 1 as "about the same", and measure your own program before choosing.

## Conditions of the comparison

- [`roracle`](https://crates.io/crates/roracle) checks the outputs and decides the order. It runs the crate once and keeps its output. Before measuring, and again after every sample, it compares the output of both sides with it. The order of the two changes with each sample.
- The ports are compiled to a static library and linked into [the Rust program](../tests/crates/src/bin/bench/main.rs) that calls the crates. The clock starts after the input is ready and stops before the result is written out for the comparison. Each sample repeats the work for about 2 ms. Freeing the results is part of the time.
- Everything is measured in several rounds, one after the other. Other work on the machine can last for seconds and slow one side more than the other, so for each scene the round with the shortest sum of the two medians is kept. The table is from 10 rounds of 10 samples.
- [The Blood side](../tests/crates/bench/bench.blood) is built with `--release --opt 3`. The Rust side uses `opt-level = 3`, fat LTO and one codegen unit, with the same instruction set (`x86-64-v3` on x86-64). Blood checks integers for overflow and Rust does not, as is usual for release builds of each.
- Both sides call what a user of the package would call.
- Floating point results that go through a mathematical library are compared after rounding to `f32`, because the last few digits differ. `robust` is compared by sign, which is what it promises. The input for `ron` leaves out combining characters: the crate writes them as `\u{…}`, and the port as they are.
- These are single scenes with made-up input, on one machine. A different input can change a ratio a lot. [The comparison of the outputs](../CRATES.md#comparing-with-the-original-crates) covers far more inputs than this page.

Not measured, because they are not ports of one crate or only help other packages: `cff`, `flatbuffers`, `http_text`, `ifd`, `json_place`, `json_value`, `kv_store`, `outline`, `packed`, `parquet_columns`, `pixelmatch`, `plan`, `png`, `rigid`, `ripple`, `sand`, `snapshot`, `sqlite` and `wasm`. Some of them have pages of their own [in this directory](README.md).
