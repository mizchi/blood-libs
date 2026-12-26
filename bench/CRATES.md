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

Intel Xeon 2.30 GHz (a virtual machine with 4 cores), Ubuntu 24.04, Blood 0.0.23, Rust 1.97.0. Times are for one pass over the input. "Ratio" is the time of the original divided by the time of the port: **above 1 the port is faster, below 1 it is slower**.

<!-- results -->
201 scenes from 132 packages. The port is more than 1.1 times as fast in 132, about the same in 44, and slower in 25, of which 6 are more than 5 times slower. The median ratio is 1.30.

| Package and scene | What is measured | Original | Its time | Port | Ratio |
| --- | --- | --- | ---: | ---: | ---: |
| [`aes`](../pkgs/aes) `ctr` | AES-128-CTR of 64 KiB | `aes` 0.9.4 | 8.86 µs | 69.6 µs | 0.13 |
| [`approx`](../pkgs/approx) `near` | Compare 5,000 pairs | `approx` 0.5.1 | 9.84 µs | 8.22 µs | 1.20 |
| [`atlas`](../pkgs/atlas) `allocate` | Place 500 rectangles in 1024 x 1024 | `etagere` 0.3.1 | 13.4 µs | 10.4 µs | 1.30 |
| [`bech32`](../pkgs/bech32) `decode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 88.6 µs | 43.8 µs | 2.02 |
| [`bech32`](../pkgs/bech32) `encode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 66.0 µs | 29.7 µs | 2.22 |
| [`bidi`](../pkgs/bidi) `levels` | 64 KiB of Hebrew, Arabic and English | `unicode-bidi` 0.3.18 | 2.35 ms | 1.30 ms | 1.80 |
| [`bimap`](../pkgs/bimap) `insert` | Insert 5,000 pairs, look each up both ways | `bimap` 0.6.3 | 753 µs | 92.6 µs | 8.13 |
| [`bincode`](../pkgs/bincode) `postcard` | Write 1,000 records | `postcard` 1.2.0 | 35.7 µs | 19.5 µs | 1.83 |
| [`bincode`](../pkgs/bincode) `read` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 82.6 µs | 62.6 µs | 1.32 |
| [`bincode`](../pkgs/bincode) `write` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 14.1 µs | 16.8 µs | 0.84 |
| [`bip39`](../pkgs/bip39) `encode` | 200 phrases of 24 words | `bip39` 3.0.0 | 110 µs | 24.2 µs | 4.55 |
| [`bip39`](../pkgs/bip39) `seed` | One seed, 2,048 rounds of HMAC-SHA-512 | `bip39` 3.0.0 | 825 µs | 765 µs | 1.08 |
| [`blowfish`](../pkgs/blowfish) `bcrypt` | bcrypt with cost 5 | `bcrypt` 0.19.3 | 1.73 ms | 1.78 ms | 0.97 |
| [`blowfish`](../pkgs/blowfish) `cbc` | Blowfish-CBC of 64 KiB | `blowfish` 0.10.0 | 482 µs | 482 µs | 1.00 |
| [`bm25`](../pkgs/bm25) `search` | 20 searches among 300 documents | `bm25` 2.3.2 | 1.92 ms | 676 µs | 2.84 |
| [`borsh`](../pkgs/borsh) `read` | 1,000 records | `borsh` 1.9.0 | 79.6 µs | 26.6 µs | 3.00 |
| [`borsh`](../pkgs/borsh) `write` | 1,000 records | `borsh` 1.9.0 | 7.77 µs | 13.0 µs | 0.60 |
| [`bs58`](../pkgs/bs58) `decode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 69.6 µs | 20.5 µs | 3.39 |
| [`bs58`](../pkgs/bs58) `encode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 149 µs | 84.1 µs | 1.77 |
| [`bson`](../pkgs/bson) `decode` | 300 records | `bson` 3.1.0 | 440 µs | 159 µs | 2.76 |
| [`bson`](../pkgs/bson) `encode` | 300 records | `bson` 3.1.0 | 47.1 µs | 40.0 µs | 1.18 |
| [`bzip2`](../pkgs/bzip2) `compress` | 128 KiB of English text, level 9 | `bzip2` 0.6.1 | 6.70 ms | 7.47 ms | 0.90 |
| [`bzip2`](../pkgs/bzip2) `decompress` | 128 KiB of English text | `bzip2` 0.6.1 | 1.86 ms | 1.65 ms | 1.13 |
| [`caseless`](../pkgs/caseless) `compatibility` | Compare 8 KiB with its upper case | `caseless` 0.2.2 | 507 µs | 409 µs | 1.24 |
| [`caseless`](../pkgs/caseless) `fold` | 64 KiB in many scripts | `caseless` 0.2.2 | 481 µs | 393 µs | 1.22 |
| [`cassowary`](../pkgs/cassowary) `layout` | A row of 30 boxes, resized 20 times | `cassowary` 0.3.0 | 994 µs | 385 µs | 2.58 |
| [`cesu8`](../pkgs/cesu8) `decode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 113 µs | 116 µs | 0.98 |
| [`cesu8`](../pkgs/cesu8) `encode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 124 µs | 67.5 µs | 1.83 |
| [`cfb`](../pkgs/cfb) `read` | 40 streams, 105 KiB | `cfb` 0.17.0 | 56.9 µs | 33.2 µs | 1.71 |
| [`cipher`](../pkgs/cipher) `cbc_decrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 7.96 µs | 85.5 µs | 0.09 |
| [`cipher`](../pkgs/cipher) `cbc_encrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 51.8 µs | 315 µs | 0.16 |
| [`cipher`](../pkgs/cipher) `ccm` | AES-128-CCM of 64 KiB | `ccm` 0.6.1 | 50.5 µs | 305 µs | 0.17 |
| [`cipher`](../pkgs/cipher) `cmac` | AES-128-CMAC of 64 KiB | `cmac` 0.8.0 | 34.6 µs | 217 µs | 0.16 |
| [`cipher`](../pkgs/cipher) `key_wrap` | Wrap 200 keys of 32 bytes | `aes-kw` 0.3.1 | 69.7 µs | 319 µs | 0.22 |
| [`cityhash`](../pkgs/cityhash) `128` | 64 KiB, version 1.1.0 | `cityhash-rs` 1.0.1 | 3.37 µs | 3.73 µs | 0.90 |
| [`cobs`](../pkgs/cobs) `decode` | 64 KiB | `cobs` 0.5.1 | 61.7 µs | 29.6 µs | 2.08 |
| [`cobs`](../pkgs/cobs) `encode` | 64 KiB | `cobs` 0.5.1 | 37.6 µs | 11.9 µs | 3.15 |
| [`color_quant`](../pkgs/color_quant) `learn` | 256 colours for 128 x 128 pixels | `color_quant` 1.1.0 | 963 µs | 749 µs | 1.29 |
| [`complex`](../pkgs/complex) `arithmetic` | 10,000 steps of z * w + c, then a division | `num-complex` 0.4.6 | 85.0 µs | 87.5 µs | 0.97 |
| [`complex`](../pkgs/complex) `exp` | exp and ln of 1,000 numbers | `num-complex` 0.4.6 | 44.1 µs | 60.3 µs | 0.73 |
| [`crc`](../pkgs/crc) `16` | CRC-16/XMODEM of 64 KiB | `crc` 3.4.0 | 159 µs | 36.3 µs | 4.37 |
| [`crc`](../pkgs/crc) `32` | CRC-32/ISO-HDLC of 64 KiB | `crc` 3.4.0 | 130 µs | 31.9 µs | 4.07 |
| [`css`](../pkgs/css) `parse` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.01 ms | 1.02 ms | 0.99 |
| [`css`](../pkgs/css) `tokenize` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 903 µs | 606 µs | 1.49 |
| [`cvss`](../pkgs/cvss) `score` | 500 vectors | `cvss` 3.0.0 | 206 µs | 67.6 µs | 3.04 |
| [`data_url`](../pkgs/data_url) `parse` | 64 KiB in base64 | `data-url` 0.3.2 | 94.0 µs | 12.8 µs | 7.35 |
| [`ddsketch`](../pkgs/ddsketch) `add` | Add 10,000 numbers, read 4 quantiles | `sketches-ddsketch` 0.4.2 | 58.4 µs | 56.2 µs | 1.04 |
| [`demangle`](../pkgs/demangle) `demangle` | 1,000 symbols, old and new | `rustc-demangle` 0.1.28 | 313 µs | 295 µs | 1.06 |
| [`des`](../pkgs/des) `triple_cbc` | 3DES-CBC of 16 KiB | `des` 0.9.0 | 1.23 ms | 927 µs | 1.32 |
| [`deunicode`](../pkgs/deunicode) `ascii` | 64 KiB in many scripts | `deunicode` 1.6.2 | 226 µs | 168 µs | 1.35 |
| [`diagnostic`](../pkgs/diagnostic) `render` | One error with 3 labels in 40 lines | `annotate-snippets` 0.12.18 | 4.05 µs | 4.11 µs | 0.98 |
| [`distr`](../pkgs/distr) `gamma` | 10,000 numbers | `rand_distr` 0.6.0 | 45.1 µs | 50.2 µs | 0.90 |
| [`distr`](../pkgs/distr) `normal` | 10,000 numbers | `rand_distr` 0.6.0 | 20.3 µs | 20.6 µs | 0.98 |
| [`email`](../pkgs/email) `parse` | 1,000 addresses | `email_address` 0.2.10 | 277 µs | 284 µs | 0.97 |
| [`encoding`](../pkgs/encoding) `latin_decode` | 64 KiB of windows-1252 | `encoding_rs` 0.8.44 | 21.5 µs | 18.9 µs | 1.14 |
| [`encoding`](../pkgs/encoding) `sjis_decode` | 48 KiB of Japanese in Shift_JIS | `encoding_rs` 0.8.44 | 113 µs | 79.9 µs | 1.41 |
| [`encoding`](../pkgs/encoding) `sjis_encode` | 64 KiB of Japanese to Shift_JIS | `encoding_rs` 0.8.44 | 622 µs | 151 µs | 4.11 |
| [`fax`](../pkgs/fax) `decode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 749 µs | 339 µs | 2.21 |
| [`fax`](../pkgs/fax) `encode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 727 µs | 349 µs | 2.09 |
| [`gcm_siv`](../pkgs/gcm_siv) `seal` | AES-256-GCM-SIV of 64 KiB | `aes-gcm-siv` 0.12.1 | 13.6 µs | 105 µs | 0.13 |
| [`graphql`](../pkgs/graphql) `parse` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 976 µs | 303 µs | 3.22 |
| [`graphql`](../pkgs/graphql) `print` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 28.3 µs | 29.6 µs | 0.96 |
| [`half`](../pkgs/half) `from_f32` | 10,000 numbers to binary16 | `half` 2.7.1 | 9.98 µs | 10.1 µs | 0.98 |
| [`half`](../pkgs/half) `to_f32` | 10,000 numbers from binary16 | `half` 2.7.1 | 18.4 µs | 18.7 µs | 0.99 |
| [`handlebars`](../pkgs/handlebars) `render` | A table of 200 rows | `handlebars` 6.4.4 | 181 µs | 68.6 µs | 2.64 |
| [`hdr`](../pkgs/hdr) `encode` | Write a histogram of 10,000 values | `hdrhistogram` 7.6.0 | 4.18 µs | 3.35 µs | 1.25 |
| [`hdr`](../pkgs/hdr) `record` | Record 10,000 values, read 4 quantiles | `hdrhistogram` 7.6.0 | 31.7 µs | 23.3 µs | 1.36 |
| [`heck`](../pkgs/heck) `camel` | 1,000 names to UpperCamelCase | `heck` 0.5.0 | 376 µs | 135 µs | 2.78 |
| [`heck`](../pkgs/heck) `snake` | 1,000 names to snake_case | `heck` 0.5.0 | 377 µs | 137 µs | 2.76 |
| [`html_parser`](../pkgs/html_parser) `parse` | A page of 40 KiB | `html5ever` 0.39.0 | 688 µs | 322 µs | 2.13 |
| [`http_auth`](../pkgs/http_auth) `parse` | 500 headers | `http-auth` 0.1.10 | 813 µs | 302 µs | 2.69 |
| [`http_range`](../pkgs/http_range) `parse` | 1,000 headers | `http-range-header` 0.4.2 | 95.6 µs | 85.3 µs | 1.12 |
| [`humantime`](../pkgs/humantime) `format` | 1,000 durations | `humantime` 2.4.0 | 246 µs | 197 µs | 1.25 |
| [`humantime`](../pkgs/humantime) `parse` | 1,000 durations | `humantime` 2.4.0 | 60.2 µs | 53.8 µs | 1.12 |
| [`inflector`](../pkgs/inflector) `plural` | 1,000 words | `Inflector` 0.11.4 | 878 µs | 344 µs | 2.56 |
| [`inflector`](../pkgs/inflector) `table_case` | 1,000 names | `Inflector` 0.11.4 | 1.08 ms | 533 µs | 2.02 |
| [`ini`](../pkgs/ini) `parse` | 2,000 entries in 100 sections | `rust-ini` 0.21.3 | 636 µs | 330 µs | 1.93 |
| [`interner`](../pkgs/interner) `intern` | 10,000 words, 1,000 of them different | `string-interner` 0.20.0 | 113 µs | 137 µs | 0.82 |
| [`iri`](../pkgs/iri) `parse` | 500 addresses, normalized | `iri-string` 0.7.16 | 250 µs | 258 µs | 0.97 |
| [`iso8601`](../pkgs/iso8601) `parse` | 1,000 moments | `ixdtf` 0.6.7 | 27.5 µs | 31.0 µs | 0.89 |
| [`itertools`](../pkgs/itertools) `combinations` | 4 out of 24 items, 10,626 combinations | `itertools` 0.14.0 | 119 µs | 50.0 µs | 2.38 |
| [`itertools`](../pkgs/itertools) `kmerge` | Merge 64 sorted lists of 128 numbers | `itertools` 0.14.0 | 180 µs | 180 µs | 1.00 |
| [`itertools`](../pkgs/itertools) `unique` | Unique values of 10,000 numbers | `itertools` 0.14.0 | 172 µs | 84.4 µs | 2.04 |
| [`js_number`](../pkgs/js_number) `format` | 10,000 numbers | `ryu-js` 1.0.4 | 510 µs | 353 µs | 1.45 |
| [`json5`](../pkgs/json5) `parse` | 90 KiB with comments | `json5` 1.3.8 | 522 µs | 386 µs | 1.35 |
| [`json5`](../pkgs/json5) `print` | 300 records | `json5` 1.3.8 | 480 µs | 159 µs | 3.01 |
| [`json_canonical`](../pkgs/json_canonical) `print` | 300 records | `serde_json_canonicalizer` 0.4.1 | 535 µs | 127 µs | 4.23 |
| [`json_comments`](../pkgs/json_comments) `strip` | 90 KiB with comments | `json-strip-comments` 3.1.3 | 73.1 µs | 67.1 µs | 1.09 |
| [`json_patch`](../pkgs/json_patch) `apply` | 600 changes to 200 records | `json-patch` 4.2.0 | 240 µs | 184 µs | 1.30 |
| [`json_patch`](../pkgs/json_patch) `merge` | One object of 200 members onto another | `json-patch` 4.2.0 | 36.3 µs | 32.1 µs | 1.13 |
| [`json_schema`](../pkgs/json_schema) `accepts` | 300 records | `jsonschema` 0.46.10 | 40.4 µs | 74.7 µs | 0.54 |
| [`jsonpath`](../pkgs/jsonpath) `query` | Three queries on 300 records | `jsonpath-rust` 1.0.13 | 427 µs | 71.7 µs | 5.95 |
| [`lab`](../pkgs/lab) `ciede2000` | 1,000 pairs of colours | `deltae` 0.3.2 | 148 µs | 133 µs | 1.12 |
| [`langid`](../pkgs/langid) `parse` | Parse and maximise 1,000 tags | `unic-langid` 0.9.6 | 86.0 µs | 90.3 µs | 0.95 |
| [`linebreak`](../pkgs/linebreak) `find` | 64 KiB of English text | `icu_segmenter` 2.4.0 | 571 µs | 316 µs | 1.81 |
| [`linkify`](../pkgs/linkify) `links` | 70 KiB of text with 300 links | `linkify` 0.12.0 | 26.6 µs | 21.5 µs | 1.24 |
| [`lzw`](../pkgs/lzw) `decode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 157 µs | 73.3 µs | 2.14 |
| [`lzw`](../pkgs/lzw) `encode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 825 µs | 448 µs | 1.84 |
| [`mail`](../pkgs/mail) `parse` | Text and an attachment, 100 KiB | `mailparse` 0.19.0 | 118 µs | 103 µs | 1.15 |
| [`mail_word`](../pkgs/mail_word) `encode` | 500 subjects in many scripts | `email-encoding` 0.4.4 | 76.0 µs | 61.7 µs | 1.23 |
| [`maxminddb`](../pkgs/maxminddb) `lookup` | 1,000 addresses, 200 networks | `maxminddb` 0.34.1 | 61.5 µs | 56.5 µs | 1.09 |
| [`multibase`](../pkgs/multibase) `base32` | Encode 64 KiB | `multibase` 0.9.3 | 29.4 µs | 19.1 µs | 1.54 |
| [`multibase`](../pkgs/multibase) `base32_decode` | Decode 102 KiB of text | `multibase` 0.9.3 | 31.8 µs | 14.9 µs | 2.13 |
| [`multibase`](../pkgs/multibase) `base62` | 1,000 numbers | `base62` 2.3.0 | 21.6 µs | 8.32 µs | 2.60 |
| [`multibase`](../pkgs/multibase) `varint` | Write and read 10,000 numbers | `unsigned-varint` 0.8.0 | 82.8 µs | 60.0 µs | 1.38 |
| [`multipart`](../pkgs/multipart) `parse` | 10 files, 64 KiB in all | `multer` 3.1.0 | 11.6 µs | 7.00 µs | 1.66 |
| [`murmur3`](../pkgs/murmur3) `128` | 64 KiB | `murmur3` 0.6.1 | 9.65 µs | 9.88 µs | 0.98 |
| [`murmur3`](../pkgs/murmur3) `32` | 64 KiB | `murmur3` 0.6.1 | 21.2 µs | 21.5 µs | 0.98 |
| [`nanoid`](../pkgs/nanoid) `generate` | 1,000 identifiers of 21 letters | `nanoid` 0.5.0 | 35.7 µs | 16.8 µs | 2.13 |
| [`natord`](../pkgs/natord) `sort` | Sort 1,000 file names | `natord` 1.0.9 | 390 µs | 199 µs | 1.95 |
| [`ndarray`](../pkgs/ndarray) `dot` | Multiply 64 x 64 matrices | `ndarray` 0.17.2 | 11.4 µs | 11.5 µs | 1.00 |
| [`ndarray`](../pkgs/ndarray) `fold_axis` | Sum the columns of a 256 x 256 array | `ndarray` 0.17.2 | 7.93 µs | 9.39 µs | 0.84 |
| [`nested_query`](../pkgs/nested_query) `parse` | 200 queries | `serde_qs` 1.1.3 | 286 µs | 224 µs | 1.28 |
| [`normalization`](../pkgs/normalization) `nfc` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 588 µs | 305 µs | 1.93 |
| [`normalization`](../pkgs/normalization) `nfd` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 453 µs | 286 µs | 1.58 |
| [`normalization`](../pkgs/normalization) `nfkc_ascii` | 64 KiB of ASCII text | `unicode-normalization` 0.1.26 | 597 µs | 101 µs | 5.89 |
| [`num_format`](../pkgs/num_format) `integer` | 2,000 numbers | `num-format` 0.4.4 | 67.6 µs | 66.4 µs | 1.02 |
| [`ogg`](../pkgs/ogg) `read` | 200 packets, 120 KiB | `ogg` 0.9.2 | 258 µs | 83.0 µs | 3.10 |
| [`ogg`](../pkgs/ogg) `write` | 200 packets, 120 KiB | `ogg` 0.9.2 | 256 µs | 77.0 µs | 3.33 |
| [`otp`](../pkgs/otp) `totp` | 500 codes with SHA-1 | `totp-rs` 6.0.0 | 104 µs | 81.2 µs | 1.28 |
| [`plist`](../pkgs/plist) `parse_binary` | 300 records | `plist` 1.11.0 | 480 µs | 363 µs | 1.32 |
| [`plist`](../pkgs/plist) `parse_xml` | 300 records | `plist` 1.11.0 | 1.09 ms | 1.05 ms | 1.04 |
| [`plist`](../pkgs/plist) `write_binary` | 300 records | `plist` 1.11.0 | 303 µs | 235 µs | 1.29 |
| [`pretty`](../pkgs/pretty) `render` | Nested calls, 100 columns | `pretty` 0.12.5 | 2.40 ms | 2.32 ms | 1.03 |
| [`pretty_hex`](../pkgs/pretty_hex) `dump` | 16 KiB | `pretty-hex` 0.5.2 | 397 µs | 237 µs | 1.67 |
| [`primes`](../pkgs/primes) `is_prime` | 1,000 odd numbers of 56 bits | `primal-check` 0.3.4 | 524 µs | 154 µs | 3.40 |
| [`priority_queue`](../pkgs/priority_queue) `push_pop` | Push 5,000 items, raise each, pop them all | `priority-queue` 2.7.0 | 791 µs | 703 µs | 1.13 |
| [`public_suffix`](../pkgs/public_suffix) `domain` | 1,000 names | `publicsuffix` 2.3.0 | 50.9 µs | 49.6 µs | 1.03 |
| [`public_suffix`](../pkgs/public_suffix) `parse` | 1,700 rules | `publicsuffix` 2.3.0 | 485 µs | 164 µs | 2.95 |
| [`quoted_printable`](../pkgs/quoted_printable) `decode` | 64 KiB of UTF-8 text, encoded | `quoted_printable` 0.5.2 | 336 µs | 201 µs | 1.67 |
| [`quoted_printable`](../pkgs/quoted_printable) `encode` | 64 KiB of UTF-8 text | `quoted_printable` 0.5.2 | 328 µs | 244 µs | 1.34 |
| [`rangemap`](../pkgs/rangemap) `insert` | Insert 2,000 ranges, look up 2,000 keys | `rangemap` 1.10.0 | 613 µs | 666 µs | 0.92 |
| [`resolv_conf`](../pkgs/resolv_conf) `parse` | One file of 12 lines | `resolv-conf` 0.7.6 | 724 ns | 798 ns | 0.91 |
| [`ripemd`](../pkgs/ripemd) `hash` | RIPEMD-160 of 64 KiB | `ripemd` 0.2.0 | 204 µs | 229 µs | 0.89 |
| [`rlp`](../pkgs/rlp) `decode` | 500 lists of 9 values | `rlp` 0.6.1 | 256 µs | 176 µs | 1.46 |
| [`rlp`](../pkgs/rlp) `encode` | 500 lists of 9 values | `rlp` 0.6.1 | 92.0 µs | 32.8 µs | 2.81 |
| [`rng`](../pkgs/rng) `pcg64` | 10,000 numbers | `rand_pcg` 0.10.3 | 13.9 µs | 16.7 µs | 0.83 |
| [`rng`](../pkgs/rng) `xoshiro256` | 10,000 numbers | `rand_xoshiro` 0.8.2 | 10.3 µs | 10.5 µs | 0.99 |
| [`robust`](../pkgs/robust) `orient2d` | 10,000 triangles, half of them almost flat | `robust` 1.2.0 | 109 µs | 42.4 µs | 2.56 |
| [`roff`](../pkgs/roff) `render` | 2,000 pieces of text | `roff` 1.1.1 | 259 µs | 51.5 µs | 5.03 |
| [`ron`](../pkgs/ron) `parse` | 300 records | `ron` 0.12.3 | 981 µs | 268 µs | 3.67 |
| [`ron`](../pkgs/ron) `print` | 300 records | `ron` 0.12.3 | 441 µs | 209 µs | 2.11 |
| [`rope`](../pkgs/rope) `edit` | 1,000 insertions and removals in 64 KiB | `ropey` 1.6.1 | 165 µs | 115 µs | 1.44 |
| [`rope`](../pkgs/rope) `lines` | Read 500 lines and their positions in 64 KiB | `ropey` 1.6.1 | 173 µs | 87.6 µs | 1.97 |
| [`rtree`](../pkgs/rtree) `bulk` | Build a tree of 5,000 points | `rstar` 0.14.0 | 484 µs | 411 µs | 1.18 |
| [`rtree`](../pkgs/rtree) `insert` | Insert 1,000 points one by one | `rstar` 0.14.0 | 510 µs | 220 µs | 2.32 |
| [`rtree`](../pkgs/rtree) `search` | 200 rectangles and 200 nearest points among 5,000 | `rstar` 0.14.0 | 229 µs | 133 µs | 1.73 |
| [`salsa20`](../pkgs/salsa20) `secretbox` | XSalsa20-Poly1305 of 64 KiB | `crypto_secretbox` 0.1.1 | 99.0 µs | 42.1 µs | 2.35 |
| [`salsa20`](../pkgs/salsa20) `stream` | 64 KiB | `salsa20` 0.11.0 | 86.1 µs | 30.0 µs | 2.87 |
| [`scale`](../pkgs/scale) `read` | 1,000 records | `parity-scale-codec` 3.8.0 | 134 µs | 113 µs | 1.19 |
| [`scale`](../pkgs/scale) `write` | 1,000 records | `parity-scale-codec` 3.8.0 | 58.5 µs | 52.3 µs | 1.12 |
| [`seahash`](../pkgs/seahash) `hash` | 64 KiB | `seahash` 4.1.0 | 11.3 µs | 11.4 µs | 1.00 |
| [`security`](../pkgs/security) `level` | 500 names | `unicode-security` 0.1.3 | 92.6 µs | 71.5 µs | 1.30 |
| [`security`](../pkgs/security) `skeleton` | 32 KiB in many scripts | `unicode-security` 0.1.3 | 742 µs | 485 µs | 1.53 |
| [`segmentation`](../pkgs/segmentation) `sentences` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 463 µs | 276 µs | 1.68 |
| [`segmentation`](../pkgs/segmentation) `words` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 535 µs | 327 µs | 1.63 |
| [`segmentation`](../pkgs/segmentation) `words_ascii` | 64 KiB of ASCII text | `unicode-segmentation` 1.14.0 | 243 µs | 260 µs | 0.93 |
| [`selectors`](../pkgs/selectors) `select` | Four selectors on a page of 40 KiB | `scraper` 0.27.0 | 69.1 µs | 59.9 µs | 1.15 |
| [`shellexpand`](../pkgs/shellexpand) `expand` | 500 paths | `shellexpand` 3.1.2 | 53.5 µs | 43.4 µs | 1.23 |
| [`shlex`](../pkgs/shlex) `join` | Quote and join 1,000 words | `shlex` 1.3.0 | 73.5 µs | 26.0 µs | 2.83 |
| [`shlex`](../pkgs/shlex) `split` | Split 1,000 quoted words | `shlex` 1.3.0 | 73.4 µs | 54.4 µs | 1.35 |
| [`slug`](../pkgs/slug) `slugify` | Titles in many scripts, 32 KiB in all | `slug` 0.1.6 | 108 µs | 111 µs | 0.97 |
| [`smallvec`](../pkgs/smallvec) `push` | Fill 2,000 lists of 4 numbers without the heap | `smallvec` 1.16.7 | 10.7 µs | 13.9 µs | 0.77 |
| [`smallvec`](../pkgs/smallvec) `spill` | Fill 1,000 lists of 8 numbers, 4 of them without the heap | `smallvec` 1.16.7 | 21.3 µs | 21.5 µs | 0.99 |
| [`smawk`](../pkgs/smawk) `online` | Online column minima of 2,000 columns | `smawk` 0.3.3 | 59.2 µs | 68.0 µs | 0.87 |
| [`sourcemap`](../pkgs/sourcemap) `lookup` | 1,000 places among 3,000 mappings | `sourcemap` 9.3.2 | 42.4 µs | 39.8 µs | 1.07 |
| [`sourcemap`](../pkgs/sourcemap) `parse` | 3,000 mappings | `sourcemap` 9.3.2 | 120 µs | 126 µs | 0.96 |
| [`spdx`](../pkgs/spdx) `allows` | Parse and decide 500 expressions | `spdx` 0.13.8 | 163 µs | 121 µs | 1.34 |
| [`stats`](../pkgs/stats) `gamma_p` | 1,000 values | `statrs` 0.19.1 | 88.3 µs | 88.6 µs | 1.00 |
| [`stats`](../pkgs/stats) `normal_cdf` | 2,000 values | `statrs` 0.19.1 | 18.0 µs | 32.4 µs | 0.56 |
| [`stats`](../pkgs/stats) `student_quantile` | 200 values | `statrs` 0.19.1 | 123 µs | 104 µs | 1.18 |
| [`stemmer`](../pkgs/stemmer) `english` | 5,000 words | `rust-stemmers` 1.2.0 | 814 µs | 606 µs | 1.34 |
| [`stringprep`](../pkgs/stringprep) `saslprep` | 1,000 names in many scripts | `stringprep` 0.1.5 | 120 µs | 103 µs | 1.16 |
| [`strsim`](../pkgs/strsim) `damerau` | Damerau-Levenshtein, 200 pairs of names | `strsim` 0.11.1 | 368 µs | 289 µs | 1.27 |
| [`strsim`](../pkgs/strsim) `jaro_winkler` | 200 pairs of names | `strsim` 0.11.1 | 132 µs | 72.4 µs | 1.83 |
| [`strsim`](../pkgs/strsim) `levenshtein` | 200 pairs of names | `strsim` 0.11.1 | 116 µs | 69.1 µs | 1.68 |
| [`structured_fields`](../pkgs/structured_fields) `dictionary` | 500 headers | `sfv` 0.17.0 | 601 µs | 381 µs | 1.58 |
| [`terminfo`](../pkgs/terminfo) `expand` | Move the cursor 200 times, set 200 colours | `terminfo` 0.9.0 | 93.5 µs | 101 µs | 0.93 |
| [`terminfo`](../pkgs/terminfo) `parse` | One entry with 133 strings | `terminfo` 0.9.0 | 19.3 µs | 6.97 µs | 2.76 |
| [`textwrap`](../pkgs/textwrap) `first_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 709 µs | 684 µs | 1.04 |
| [`textwrap`](../pkgs/textwrap) `optimal_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 2.10 ms | 1.47 ms | 1.43 |
| [`tiff`](../pkgs/tiff) `read` | 200 x 200 pixels in RGB, LZW | `tiff` 0.11.3 | 636 µs | 447 µs | 1.42 |
| [`tinytemplate`](../pkgs/tinytemplate) `render` | A table of 200 rows | `tinytemplate` 1.2.1 | 62.9 µs | 57.3 µs | 1.10 |
| [`tree`](../pkgs/tree) `show` | 1,000 nodes | `termtree` 1.0.0 | 34.6 µs | 23.7 µs | 1.46 |
| [`truncate`](../pkgs/truncate) `end` | 1,000 names to 12 columns | `unicode-truncate` 2.0.1 | 64.4 µs | 58.5 µs | 1.10 |
| [`ttf`](../pkgs/ttf) `outline` | Outlines of 200 characters | `ttf-parser` 0.25.1 | 73.6 µs | 81.6 µs | 0.90 |
| [`twofish`](../pkgs/twofish) `cbc` | Twofish-256-CBC of 64 KiB | `twofish` 0.8.0 | 23.7 ms | 364 µs | 64.97 |
| [`ucd`](../pkgs/ucd) `identifiers` | Which characters of 64 KiB can start or continue a name | `unicode-ident` 1.0.27 | 114 µs | 157 µs | 0.72 |
| [`ucd`](../pkgs/ucd) `script` | The script of each character in 64 KiB | `unicode-script` 0.5.9 | 757 µs | 168 µs | 4.50 |
| [`ulid`](../pkgs/ulid) `format` | 1,000 identifiers | `ulid` 3.0.0 | 28.3 µs | 22.1 µs | 1.28 |
| [`ulid`](../pkgs/ulid) `parse` | 1,000 identifiers | `ulid` 3.0.0 | 9.79 µs | 9.21 µs | 1.06 |
| [`unescaper`](../pkgs/unescaper) `unescape` | 64 KiB with an escape in most sentences | `unescaper` 0.2.0 | 266 µs | 54.4 µs | 4.90 |
| [`union_find`](../pkgs/union_find) `union` | 10,000 unions of 10,000 keys, then find each | `ena` 0.14.4 | 259 µs | 236 µs | 1.10 |
| [`unit_prefix`](../pkgs/unit_prefix) `decimal` | 10,000 numbers | `unit-prefix` 0.5.2 | 69.4 µs | 72.9 µs | 0.95 |
| [`version`](../pkgs/version) `compare` | 1,000 pairs | `version-compare` 0.2.2 | 103 µs | 25.7 µs | 4.00 |
| [`wildmatch`](../pkgs/wildmatch) `matches` | Two patterns against 1,000 names | `wildmatch` 2.7.0 | 95.0 µs | 84.6 µs | 1.12 |
| [`winnow`](../pkgs/winnow) `sum` | Evaluate 16 KiB of nested sums | `winnow` 1.0.5 | 58.1 µs | 61.8 µs | 0.94 |
| [`y4m`](../pkgs/y4m) `copy` | Read and write 20 frames of 160 x 120 | `y4m` 0.8.0 | 50.3 µs | 36.0 µs | 1.40 |
| [`z85`](../pkgs/z85) `decode` | 80 KiB of text | `z85` 3.0.7 | 48.9 µs | 29.6 µs | 1.65 |
| [`z85`](../pkgs/z85) `encode` | 64 KiB | `z85` 3.0.7 | 63.9 µs | 65.0 µs | 0.98 |
| [`zopfli`](../pkgs/zopfli) `deflate` | 8 KiB of text, 5 iterations | `zopfli` 0.8.4 | 15.5 ms | 16.1 ms | 0.97 |
<!-- /results -->

## What made ports slow, and what fixed them

In the first measurement, 68 scenes took more than twice as long as the crate, and the median ratio was 0.78. Now it is 7 scenes, all of them AES, and the median is 1.30. The instructions each function executes were counted with Valgrind, and the code was read. Most of the slow ones had one of these causes. The numbers are the ratios before and after the change, so they can differ a little from the table above, which was measured later.

| Cause | Scenes | Change |
| --- | --- | --- |
| Copied the rest of the input for every token, so that the time grew with the square of its length | `winnow.sum` 0.06 → 1.05, `segmentation.words` 0.36 → 1.72, `ron.parse` 0.25 → 3.5 | Search from a position, or borrow the bytes |
| Built, copied or searched the same table for every call | `bip39.encode` 0.04 → 2.3, `fax.decode` 0.24 → 2.7, `stemmer.english` 0.14 → 1.32, `cvss.score` 0.24 → 2.9, `spdx.allows` 0.31 → 1.26 | Constants computed by the compiler, with numbers in place of texts |
| Wrote one byte or one character at a time | `z85.encode` 0.21 → 1.17, `z85.decode` 0.10 → 1.27, `multibase.base32` 0.13 → 1.77, `multibase.base32_decode` 0.08 → 1.89, `ulid.format` 0.12 → 1.23, `num_format.integer` 0.27 → 0.96, `encoding.latin_decode` 0.09 → 1.03, `data_url.parse` 0.19 → 10, `mail.parse` 0.25 → 1.34 | Whole runs or groups at once, into space reserved before |
| Counted, compared or multiplied one element at a time | `rope.edit` 0.007 → 1.40, `rope.lines` 0.06 → 2.0, `ndarray.dot` 0.05 → 1.09, `interner.intern` 0.40 → 0.83 | SIMD, and an order that follows the memory |
| Copied nodes, and looked at all of them | `rtree.insert` 0.08 → 2.2, `rtree.bulk` 0.38 → 1.28, `rtree.search` 0.46 → 1.86, `atlas.allocate` 0.28 → 1.19, `pretty.render` 0.63 → 1.03 | Children kept in place, and only those that can matter are looked at |
| Took the smallest possible steps through codes, checksums and letters | `crc.32` 0.98 → 4.1, `ogg.read` 0.96 → 3.1, `ogg.write` 0.98 → 3.3, `heck.snake` 0.96 → 2.8, `bzip2.decompress` 0.82 → 1.13 | Tables for several bits or bytes at once, and a way of its own for ASCII |
| Prepared or read things before it was known that they matter | `maxminddb.lookup` 0.35 → 1.09, `selectors.select` 0.64 → 1.15, `public_suffix.domain` 0.76 → 1.03, `demangle.demangle` 0.86 → 1.06 | Look first, then copy. Skip the parts of a record that nobody asked for |
| Kept the position of a writer in memory | `borsh.write` 0.32 → 0.60, `bincode.write` 0.53 → 0.84, `bincode.postcard` 0.87 → 1.83 | Small methods that are always inlined, and a step that grows the buffer without seeing the writer |
| Took the exact but long way for every value | `robust.orient2d` 0.13 → 2.0, `ddsketch.add` 0.49 → 1.10, `stats.student_quantile` 0.24 → 1.08 | A short way that settles nearly all cases first |
| Computed AES one block at a time, bit by bit | `aes.ctr` 0.001 → 0.13, `cipher.cbc_decrypt` 0.001 → 0.24, `cipher.cbc_encrypt` 0.004 → 0.17, `cipher.cmac` 0.003 → 0.16, `gcm_siv.seal` 0.001 → 0.18 | 16 blocks at once in bit planes, or table lookups within a SIMD register |

[The guide to Blood](../docs/using-blood.md#what-brought-the-ports-up-to-the-crates) lists what to write instead of what, with the gain of each.

Four scenes were changed as well, because the Blood side did more work than the Rust side: `css.parse` copied the body of each rule, `nanoid.generate` filled its buffer one byte at a time, the sums in `ndarray.fold_axis` checked for overflow, and `ucd.identifiers` counted with branches.

Two more use a function that was added to the port for this. `maxminddb.lookup` calls `lookup_path`, which reads one field, because the crate also decodes only the field that is asked for. `borsh.write` uses `Writer` in place of the functions that append to a `Vec<u8>`. With the functions they used before, their ratios were 0.35 and 0.32.

## Why some are still slower

- **`aes` and what is built on it** (`cipher`, `gcm_siv`). The crate uses the AES instructions of the processor. Blood gives these only to its own standard library, so the port has to compute the rounds with ordinary SIMD. It never looks up a table at a place that depends on the key. Where each block needs the result of the one before, as in CBC encryption and CMAC, blocks can't be computed side by side either.
- **`borsh.write`.** Every value checks whether there is room, and the lengths of the texts are random, so the processor often guesses the next branch wrong.
- **`json_schema`.** The port counts its steps so that a schema can't run for ever, and `std.json` keeps numbers as text until they are compared.
- **`stats.normal_cdf`, `complex.exp`, `ucd.identifiers`.** Most of the time is in `erfc`, `exp`, `sin_cos` and `str.chars` of the standard library.

## Why some are faster

- `twofish` first prepares tables that depend on the key. The crate computes every byte again.
- `bimap` in Rust uses the maps of the standard library, whose SipHash resists chosen keys but is slow for small numbers.
- A port often does less than the crate. The READMEs of the ports say how they differ. Read a high ratio as "fast enough", not as "better".

## How much the version and the options matter

This was measured before the ports were made faster. With Blood 0.0.22 instead of 0.0.23, their times changed by less than 5% in 153 of the 201 scenes, but 6 took more than 1.5 times as long with 0.0.23, and 4 less than two thirds of the time. One of these 4, `ndarray` `fold_axis`, had to be rewritten for 0.0.23. Blood compiles a program as many object files, and a small function that ends up in another file than its caller is no longer inlined. That split can differ between versions. `--lto thin` inlines across the files, and brings back 4 of the 6:

| Port | 0.0.22 | 0.0.23 | 0.0.23 with `--lto thin` |
| --- | ---: | ---: | ---: |
| `approx` `near` | 14.1 µs | 34.2 µs | 14.1 µs |
| `rtree` `insert` | 4.87 ms | 8.07 ms | 5.08 ms |
| `borsh` `write` | 24.8 µs | 40.1 µs | 23.2 µs |
| `itertools` `combinations` | 68.7 µs | 106 µs | 71.4 µs |
| `shlex` `join` | 94.5 µs | 156 µs | 138 µs |
| `sourcemap` `lookup` | 39.1 µs | 65.2 µs | 67.3 µs |

It is not faster everywhere. The median of all scenes changed by 1%, 46 became more than 1.1 times as fast and 23 more than 1.1 times slower. `ndarray` `fold_axis`, `distr` `gamma`, `half` `from_f32` and `rng` `xoshiro256` took more than twice as long. The table above is without it, as that is what `--release` does. Read a ratio near 1 as "about the same", and measure your own program before choosing.

## Conditions of the comparison

- [`roracle`](https://crates.io/crates/roracle) checks the outputs and decides the order. It runs the crate once and keeps its output. Before measuring, and again after every sample, it compares the output of both sides with it. The order of the two changes with each sample.
- The ports are compiled to a static library and linked into [the Rust program](../tests/crates/src/bin/bench/main.rs) that calls the crates. The clock starts after the input is ready and stops before the result is written out for the comparison. Each sample repeats the work for about 2 ms. Freeing the results is part of the time.
- Everything is measured in several rounds, one after the other. Other work on the machine can last for seconds and slow one side more than the other, so for each scene the round with the shortest sum of the two medians is kept. The table is from 10 rounds of 10 samples.
- [The Blood side](../tests/crates/bench/bench.blood) is built with `--release --opt 3`. The Rust side uses `opt-level = 3`, fat LTO and one codegen unit, with the same instruction set (`x86-64-v3` on x86-64). Blood checks integers for overflow and Rust does not, as is usual for release builds of each.
- Both sides call what a user of the package would call.
- Floating point results that go through a mathematical library are compared after rounding to `f32`, because the last few digits differ. `robust` is compared by sign, which is what it promises. The input for `ron` leaves out combining characters: the crate writes them as `\u{…}`, and the port as they are.
- These are single scenes with made-up input, on one machine. A different input can change a ratio a lot. [The comparison of the outputs](../CRATES.md#comparing-with-the-original-crates) covers far more inputs than this page.

Not measured, because they are not ports of one crate or only help other packages: `cff`, `flatbuffers`, `http_text`, `ifd`, `json_place`, `json_value`, `kv_store`, `outline`, `packed`, `parquet_columns`, `pixelmatch`, `plan`, `png`, `rigid`, `ripple`, `sand`, `snapshot`, `sqlite`, `wasm`, `wasm_bind` and `wit_bind`. Some of them have pages of their own [in this directory](README.md).
