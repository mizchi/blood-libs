# Speed of the ports against the original crates

`just crates-bench` gives [the ports of Rust crates](../CRATES.md) and the crates themselves the same input. It checks that both return the same output, and measures them in turns in one process. It fails if any output differs. Blood and Rust are required.

```sh
just crates-bench              # everything; the first run compiles for several minutes
just crates-bench css bzip2    # only these packages
just crates-bench css.parse    # only this scene
just crates-bench --write      # measure everything and rewrite the table below, and those in the READMEs
just crates-bench --index      # do not measure: make the list in pkgs/README.md again from the table below
just crates-bench --check 1000 # do not measure: compare the data structures on 1,000 random inputs each
```

`--samples` and `--rounds` set how much is measured. The measurements are saved in `dist/crates/bench.json`.

## Results

Intel Xeon 2.80 GHz (a virtual machine with 4 cores), Ubuntu 24.04, Blood 0.0.23, Rust 1.97.0. Times are for one pass over the input. "Ratio" is the time of the original divided by the time of the port: **above 1 the port is faster, below 1 it is slower**.

<!-- results -->
254 scenes from 154 packages. The port is more than 1.1 times as fast in 163, about the same in 60, and slower in 31, of which 2 are more than 5 times slower. The median ratio is 1.25.

| Package and scene | What is measured | Original | Its time | Port | Ratio |
| --- | --- | --- | ---: | ---: | ---: |
| [`aes`](../pkgs/aes) `ctr` | AES-128-CTR of 64 KiB | `aes` 0.9.4 | 18.1 µs | 102 µs | 0.18 |
| [`aho_corasick`](../pkgs/aho_corasick) `build` | Build a finder for 4,000 paths | `daachorse` 5.1.0 | 8.82 ms | 7.92 ms | 1.11 |
| [`aho_corasick`](../pkgs/aho_corasick) `chars` | Find 500 words in 100 KB of Japanese | `daachorse` 5.1.0 | 424 µs | 537 µs | 0.79 |
| [`aho_corasick`](../pkgs/aho_corasick) `find` | Find 500 words in 100 KB of English | `daachorse` 5.1.0 | 476 µs | 568 µs | 0.84 |
| [`aho_corasick`](../pkgs/aho_corasick) `rare` | Find 20 rare words in 100 KB of English | `daachorse` 5.1.0 | 86.5 µs | 68.8 µs | 1.26 |
| [`approx`](../pkgs/approx) `near` | Compare 5,000 pairs | `approx` 0.5.1 | 13.9 µs | 11.4 µs | 1.22 |
| [`arraydeque`](../pkgs/arraydeque) `queue` | 10,000 pushes and pops at both ends | `arraydeque` 0.5.1 | 98.0 µs | 137 µs | 0.71 |
| [`atlas`](../pkgs/atlas) `allocate` | Place 500 rectangles in 1024 x 1024 | `etagere` 0.3.1 | 29.6 µs | 26.1 µs | 1.13 |
| [`bech32`](../pkgs/bech32) `decode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 118 µs | 64.5 µs | 1.83 |
| [`bech32`](../pkgs/bech32) `encode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 90.0 µs | 43.1 µs | 2.09 |
| [`bidi`](../pkgs/bidi) `levels` | 64 KiB of Hebrew, Arabic and English | `unicode-bidi` 0.3.18 | 3.92 ms | 2.36 ms | 1.66 |
| [`bimap`](../pkgs/bimap) `insert` | Insert 5,000 pairs, look each up both ways | `bimap` 0.6.3 | 1.39 ms | 175 µs | 7.98 |
| [`bincode`](../pkgs/bincode) `postcard` | Write 1,000 records | `postcard` 1.2.0 | 61.8 µs | 59.5 µs | 1.04 |
| [`bincode`](../pkgs/bincode) `read` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 145 µs | 112 µs | 1.29 |
| [`bincode`](../pkgs/bincode) `write` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 34.0 µs | 45.8 µs | 0.74 |
| [`bip39`](../pkgs/bip39) `encode` | 200 phrases of 24 words | `bip39` 3.0.0 | 174 µs | 83.3 µs | 2.09 |
| [`bip39`](../pkgs/bip39) `seed` | One seed, 2,048 rounds of HMAC-SHA-512 | `bip39` 3.0.0 | 1.33 ms | 1.13 ms | 1.18 |
| [`bit_packing`](../pkgs/bit_packing) `pack` | Pack 10,240 numbers in rising order | `bitpacking` 0.9.3 | 5.36 µs | 4.72 µs | 1.14 |
| [`bit_packing`](../pkgs/bit_packing) `unpack` | Unpack 10,240 numbers in rising order | `bitpacking` 0.9.3 | 3.83 µs | 4.07 µs | 0.94 |
| [`bit_vec`](../pkgs/bit_vec) `logic` | Or, and, xor and count of 100,000 bits | `bit-vec` 0.8.0 | 2.98 µs | 1.84 µs | 1.62 |
| [`bit_vec`](../pkgs/bit_vec) `push` | Push 20,000 bits and set 5,000 | `bit-vec` 0.8.0 | 81.8 µs | 62.9 µs | 1.30 |
| [`bit_vec`](../pkgs/bit_vec) `read` | Read 100,000 bits one by one | `bit-vec` 0.8.0 | 122 µs | 122 µs | 1.00 |
| [`blowfish`](../pkgs/blowfish) `bcrypt` | bcrypt with cost 5 | `bcrypt` 0.19.3 | 2.14 ms | 2.21 ms | 0.97 |
| [`blowfish`](../pkgs/blowfish) `cbc` | Blowfish-CBC of 64 KiB | `blowfish` 0.10.0 | 602 µs | 598 µs | 1.01 |
| [`bm25`](../pkgs/bm25) `search` | 20 searches among 300 documents | `bm25` 2.3.2 | 3.46 ms | 1.19 ms | 2.90 |
| [`borsh`](../pkgs/borsh) `read` | 1,000 records | `borsh` 1.9.0 | 142 µs | 72.7 µs | 1.96 |
| [`borsh`](../pkgs/borsh) `write` | 1,000 records | `borsh` 1.9.0 | 22.3 µs | 23.8 µs | 0.94 |
| [`bs58`](../pkgs/bs58) `decode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 109 µs | 47.2 µs | 2.30 |
| [`bs58`](../pkgs/bs58) `encode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 249 µs | 171 µs | 1.46 |
| [`bson`](../pkgs/bson) `decode` | 300 records | `bson` 3.1.0 | 850 µs | 343 µs | 2.48 |
| [`bson`](../pkgs/bson) `encode` | 300 records | `bson` 3.1.0 | 86.2 µs | 76.2 µs | 1.13 |
| [`bzip2`](../pkgs/bzip2) `compress` | 128 KiB of English text, level 9 | `bzip2` 0.6.1 | 10.9 ms | 9.98 ms | 1.09 |
| [`bzip2`](../pkgs/bzip2) `decompress` | 128 KiB of English text | `bzip2` 0.6.1 | 3.14 ms | 2.50 ms | 1.25 |
| [`caseless`](../pkgs/caseless) `compatibility` | Compare 8 KiB with its upper case | `caseless` 0.2.2 | 910 µs | 881 µs | 1.03 |
| [`caseless`](../pkgs/caseless) `fold` | 64 KiB in many scripts | `caseless` 0.2.2 | 893 µs | 735 µs | 1.22 |
| [`cassowary`](../pkgs/cassowary) `layout` | A row of 30 boxes, resized 20 times | `cassowary` 0.3.0 | 1.56 ms | 734 µs | 2.12 |
| [`cesu8`](../pkgs/cesu8) `decode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 171 µs | 37.8 µs | 4.52 |
| [`cesu8`](../pkgs/cesu8) `encode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 200 µs | 164 µs | 1.22 |
| [`cfb`](../pkgs/cfb) `read` | 40 streams, 105 KiB | `cfb` 0.17.0 | 107 µs | 65.3 µs | 1.63 |
| [`cipher`](../pkgs/cipher) `cbc_decrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 28.4 µs | 107 µs | 0.27 |
| [`cipher`](../pkgs/cipher) `cbc_encrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 81.7 µs | 389 µs | 0.21 |
| [`cipher`](../pkgs/cipher) `ccm` | AES-128-CCM of 64 KiB | `ccm` 0.6.1 | 82.6 µs | 283 µs | 0.29 |
| [`cipher`](../pkgs/cipher) `cmac` | AES-128-CMAC of 64 KiB | `cmac` 0.8.0 | 54.7 µs | 251 µs | 0.22 |
| [`cipher`](../pkgs/cipher) `key_wrap` | Wrap 200 keys of 32 bytes | `aes-kw` 0.3.1 | 97.9 µs | 362 µs | 0.27 |
| [`cityhash`](../pkgs/cityhash) `128` | 64 KiB, version 1.1.0 | `cityhash-rs` 1.0.1 | 4.50 µs | 4.59 µs | 0.98 |
| [`cobs`](../pkgs/cobs) `decode` | 64 KiB | `cobs` 0.5.1 | 132 µs | 83.9 µs | 1.58 |
| [`cobs`](../pkgs/cobs) `encode` | 64 KiB | `cobs` 0.5.1 | 123 µs | 25.3 µs | 4.86 |
| [`color_quant`](../pkgs/color_quant) `learn` | 256 colours for 128 x 128 pixels | `color_quant` 1.1.0 | 1.72 ms | 1.54 ms | 1.12 |
| [`complex`](../pkgs/complex) `arithmetic` | 10,000 steps of z * w + c, then a division | `num-complex` 0.4.6 | 119 µs | 117 µs | 1.01 |
| [`complex`](../pkgs/complex) `exp` | exp and ln of 1,000 numbers | `num-complex` 0.4.6 | 88.2 µs | 96.2 µs | 0.92 |
| [`crc`](../pkgs/crc) `16` | CRC-16/XMODEM of 64 KiB | `crc` 3.4.0 | 179 µs | 43.8 µs | 4.08 |
| [`crc`](../pkgs/crc) `32` | CRC-32/ISO-HDLC of 64 KiB | `crc` 3.4.0 | 160 µs | 39.8 µs | 4.00 |
| [`css`](../pkgs/css) `parse` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.87 ms | 1.76 ms | 1.06 |
| [`css`](../pkgs/css) `tokenize` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 1.54 ms | 1.06 ms | 1.45 |
| [`cvss`](../pkgs/cvss) `score` | 500 vectors | `cvss` 3.0.0 | 348 µs | 138 µs | 2.53 |
| [`data_url`](../pkgs/data_url) `parse` | 64 KiB in base64 | `data-url` 0.3.2 | 240 µs | 17.8 µs | 13.43 |
| [`ddsketch`](../pkgs/ddsketch) `add` | Add 10,000 numbers, read 4 quantiles | `sketches-ddsketch` 0.4.2 | 122 µs | 120 µs | 1.02 |
| [`demangle`](../pkgs/demangle) `demangle` | 1,000 symbols, old and new | `rustc-demangle` 0.1.28 | 608 µs | 456 µs | 1.33 |
| [`des`](../pkgs/des) `triple_cbc` | 3DES-CBC of 16 KiB | `des` 0.9.0 | 2.22 ms | 1.39 ms | 1.59 |
| [`deunicode`](../pkgs/deunicode) `ascii` | 64 KiB in many scripts | `deunicode` 1.6.2 | 349 µs | 279 µs | 1.25 |
| [`diagnostic`](../pkgs/diagnostic) `render` | One error with 3 labels in 40 lines | `annotate-snippets` 0.12.18 | 7.78 µs | 7.67 µs | 1.01 |
| [`distr`](../pkgs/distr) `gamma` | 10,000 numbers | `rand_distr` 0.6.0 | 79.7 µs | 89.1 µs | 0.89 |
| [`distr`](../pkgs/distr) `normal` | 10,000 numbers | `rand_distr` 0.6.0 | 42.7 µs | 31.5 µs | 1.36 |
| [`double_array`](../pkgs/double_array) `build` | Build a double array of 4,000 paths | `yada` 0.7.0 | 63.2 ms | 5.87 ms | 10.76 |
| [`double_array`](../pkgs/double_array) `get` | Look up 4,000 paths | `yada` 0.7.0 | 268 µs | 270 µs | 0.99 |
| [`double_array`](../pkgs/double_array) `prefixes` | Find the words at every place of 10 kB of text | `yada` 0.7.0 | 120 µs | 95.0 µs | 1.27 |
| [`ego_tree`](../pkgs/ego_tree) `build` | Append 5,000 nodes to parents all over the tree | `ego-tree` 0.11.1 | 106 µs | 117 µs | 0.90 |
| [`ego_tree`](../pkgs/ego_tree) `move` | Move 5,000 nodes under the root | `ego-tree` 0.11.1 | 72.2 µs | 79.5 µs | 0.91 |
| [`ego_tree`](../pkgs/ego_tree) `walk` | Visit 5,000 nodes in order | `ego-tree` 0.11.1 | 56.7 µs | 53.7 µs | 1.06 |
| [`email`](../pkgs/email) `parse` | 1,000 addresses | `email_address` 0.2.10 | 487 µs | 150 µs | 3.24 |
| [`encoding`](../pkgs/encoding) `latin_decode` | 64 KiB of windows-1252 | `encoding_rs` 0.8.44 | 48.9 µs | 31.6 µs | 1.55 |
| [`encoding`](../pkgs/encoding) `sjis_decode` | 48 KiB of Japanese in Shift_JIS | `encoding_rs` 0.8.44 | 193 µs | 175 µs | 1.10 |
| [`encoding`](../pkgs/encoding) `sjis_encode` | 64 KiB of Japanese to Shift_JIS | `encoding_rs` 0.8.44 | 622 µs | 309 µs | 2.01 |
| [`fax`](../pkgs/fax) `decode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 1.65 ms | 498 µs | 3.30 |
| [`fax`](../pkgs/fax) `encode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 1.30 ms | 631 µs | 2.06 |
| [`fst`](../pkgs/fst) `build` | Build a map of 4,000 paths | `fst` 0.4.7 | 4.24 ms | 1.66 ms | 2.55 |
| [`fst`](../pkgs/fst) `fuzzy` | Find 5 words within 2 changes among 4,000 paths | `fst` 0.4.7 | 80.6 µs | 80.7 µs | 1.00 |
| [`fst`](../pkgs/fst) `get` | Look up 4,000 paths | `fst` 0.4.7 | 1.32 ms | 1.51 ms | 0.87 |
| [`fst`](../pkgs/fst) `stream` | Go through a map of 4,000 paths | `fst` 0.4.7 | 957 µs | 806 µs | 1.19 |
| [`fst`](../pkgs/fst) `union` | Merge three maps of 2,000 paths | `fst` 0.4.7 | 2.08 ms | 1.67 ms | 1.24 |
| [`fuse_filter`](../pkgs/fuse_filter) `build` | Build a filter of 50,000 numbers | `xorf` 0.13.0 | 1.46 ms | 1.82 ms | 0.80 |
| [`fuse_filter`](../pkgs/fuse_filter) `contains` | Ask for 50,000 numbers | `xorf` 0.13.0 | 234 µs | 247 µs | 0.95 |
| [`gcm_siv`](../pkgs/gcm_siv) `seal` | AES-256-GCM-SIV of 64 KiB | `aes-gcm-siv` 0.12.1 | 32.6 µs | 171 µs | 0.19 |
| [`graphql`](../pkgs/graphql) `parse` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 1.87 ms | 786 µs | 2.38 |
| [`graphql`](../pkgs/graphql) `print` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 51.9 µs | 54.4 µs | 0.95 |
| [`grid`](../pkgs/grid) `insert` | Insert 20 columns and 20 rows, take 20 away | `grid` 0.18.0 | 815 µs | 421 µs | 1.94 |
| [`grid`](../pkgs/grid) `turn` | Turn a grid of 100 by 80 and flip it | `grid` 0.18.0 | 5.93 µs | 11.6 µs | 0.51 |
| [`half`](../pkgs/half) `from_f32` | 10,000 numbers to binary16 | `half` 2.7.1 | 12.2 µs | 12.3 µs | 1.00 |
| [`half`](../pkgs/half) `to_f32` | 10,000 numbers from binary16 | `half` 2.7.1 | 21.1 µs | 21.2 µs | 1.00 |
| [`handlebars`](../pkgs/handlebars) `render` | A table of 200 rows | `handlebars` 6.4.4 | 340 µs | 124 µs | 2.74 |
| [`hashbag`](../pkgs/hashbag) `count` | Count 10,000 numbers of 1,000 kinds | `hashbag` 0.1.13 | 179 µs | 107 µs | 1.67 |
| [`hashbag`](../pkgs/hashbag) `difference` | What one bag of 5,000 has more than another | `hashbag` 0.1.13 | 91.5 µs | 46.3 µs | 1.98 |
| [`hdr`](../pkgs/hdr) `encode` | Write a histogram of 10,000 values | `hdrhistogram` 7.6.0 | 7.55 µs | 8.06 µs | 0.94 |
| [`hdr`](../pkgs/hdr) `record` | Record 10,000 values, read 4 quantiles | `hdrhistogram` 7.6.0 | 65.8 µs | 45.3 µs | 1.45 |
| [`heck`](../pkgs/heck) `camel` | 1,000 names to UpperCamelCase | `heck` 0.5.0 | 700 µs | 218 µs | 3.21 |
| [`heck`](../pkgs/heck) `snake` | 1,000 names to snake_case | `heck` 0.5.0 | 701 µs | 219 µs | 3.20 |
| [`html_parser`](../pkgs/html_parser) `parse` | A page of 40 KiB | `html5ever` 0.39.0 | 1.31 ms | 711 µs | 1.84 |
| [`http_auth`](../pkgs/http_auth) `parse` | 500 headers | `http-auth` 0.1.10 | 1.05 ms | 726 µs | 1.45 |
| [`http_range`](../pkgs/http_range) `parse` | 1,000 headers | `http-range-header` 0.4.2 | 186 µs | 189 µs | 0.98 |
| [`humantime`](../pkgs/humantime) `format` | 1,000 durations | `humantime` 2.4.0 | 405 µs | 347 µs | 1.17 |
| [`humantime`](../pkgs/humantime) `parse` | 1,000 durations | `humantime` 2.4.0 | 122 µs | 111 µs | 1.10 |
| [`inflector`](../pkgs/inflector) `plural` | 1,000 words | `Inflector` 0.11.4 | 1.79 ms | 682 µs | 2.62 |
| [`inflector`](../pkgs/inflector) `table_case` | 1,000 names | `Inflector` 0.11.4 | 2.19 ms | 946 µs | 2.31 |
| [`ini`](../pkgs/ini) `parse` | 2,000 entries in 100 sections | `rust-ini` 0.21.3 | 1.35 ms | 618 µs | 2.18 |
| [`interner`](../pkgs/interner) `intern` | 10,000 words, 1,000 of them different | `string-interner` 0.20.0 | 203 µs | 198 µs | 1.02 |
| [`interval_tree`](../pkgs/interval_tree) `build` | Build a tree of 5,000 intervals | `sif-itree` 0.4.1 | 137 µs | 159 µs | 0.86 |
| [`interval_tree`](../pkgs/interval_tree) `query` | 2,000 queries of 5,000 intervals | `sif-itree` 0.4.1 | 313 µs | 416 µs | 0.75 |
| [`iri`](../pkgs/iri) `parse` | 500 addresses, normalized | `iri-string` 0.7.16 | 425 µs | 453 µs | 0.94 |
| [`iso8601`](../pkgs/iso8601) `parse` | 1,000 moments | `ixdtf` 0.6.7 | 67.0 µs | 60.0 µs | 1.12 |
| [`itertools`](../pkgs/itertools) `combinations` | 4 out of 24 items, 10,626 combinations | `itertools` 0.14.0 | 251 µs | 62.0 µs | 4.04 |
| [`itertools`](../pkgs/itertools) `kmerge` | Merge 64 sorted lists of 128 numbers | `itertools` 0.14.0 | 226 µs | 228 µs | 0.99 |
| [`itertools`](../pkgs/itertools) `unique` | Unique values of 10,000 numbers | `itertools` 0.14.0 | 283 µs | 167 µs | 1.70 |
| [`js_number`](../pkgs/js_number) `format` | 10,000 numbers | `ryu-js` 1.0.4 | 869 µs | 566 µs | 1.54 |
| [`json5`](../pkgs/json5) `parse` | 90 KiB with comments | `json5` 1.3.8 | 1.00 ms | 843 µs | 1.19 |
| [`json5`](../pkgs/json5) `print` | 300 records | `json5` 1.3.8 | 1.00 ms | 387 µs | 2.60 |
| [`json_canonical`](../pkgs/json_canonical) `print` | 300 records | `serde_json_canonicalizer` 0.4.1 | 1.13 ms | 252 µs | 4.48 |
| [`json_comments`](../pkgs/json_comments) `strip` | 90 KiB with comments | `json-strip-comments` 3.1.3 | 112 µs | 54.8 µs | 2.04 |
| [`json_patch`](../pkgs/json_patch) `apply` | 600 changes to 200 records | `json-patch` 4.2.0 | 473 µs | 386 µs | 1.22 |
| [`json_patch`](../pkgs/json_patch) `merge` | One object of 200 members onto another | `json-patch` 4.2.0 | 77.7 µs | 65.3 µs | 1.19 |
| [`json_schema`](../pkgs/json_schema) `accepts` | 300 records | `jsonschema` 0.46.10 | 74.7 µs | 130 µs | 0.58 |
| [`jsonpath`](../pkgs/jsonpath) `query` | Three queries on 300 records | `jsonpath-rust` 1.0.13 | 860 µs | 136 µs | 6.34 |
| [`lab`](../pkgs/lab) `ciede2000` | 1,000 pairs of colours | `deltae` 0.3.2 | 228 µs | 233 µs | 0.98 |
| [`langid`](../pkgs/langid) `parse` | Parse and maximise 1,000 tags | `unic-langid` 0.9.6 | 144 µs | 163 µs | 0.88 |
| [`linebreak`](../pkgs/linebreak) `find` | 64 KiB of English text | `icu_segmenter` 2.4.0 | 1.05 ms | 561 µs | 1.88 |
| [`linked_list`](../pkgs/linked_list) `move` | Move each of 5,000 items after another, remove half, walk | `dlv-list` 0.6.0 | 116 µs | 127 µs | 0.91 |
| [`linkify`](../pkgs/linkify) `links` | 70 KiB of text with 300 links | `linkify` 0.12.0 | 48.6 µs | 43.9 µs | 1.11 |
| [`litemap`](../pkgs/litemap) `build` | Collect 5,000 pairs in any order | `litemap` 0.8.3 | 151 µs | 124 µs | 1.22 |
| [`litemap`](../pkgs/litemap) `get` | Look up 5,000 keys in a map of 5,000 | `litemap` 0.8.3 | 161 µs | 244 µs | 0.66 |
| [`litemap`](../pkgs/litemap) `insert` | Insert 1,000 pairs one by one | `litemap` 0.8.3 | 81.0 µs | 157 µs | 0.52 |
| [`lzw`](../pkgs/lzw) `decode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 254 µs | 148 µs | 1.71 |
| [`lzw`](../pkgs/lzw) `encode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 1.20 ms | 683 µs | 1.76 |
| [`mail`](../pkgs/mail) `parse` | Text and an attachment, 100 KiB | `mailparse` 0.19.0 | 248 µs | 188 µs | 1.32 |
| [`mail_word`](../pkgs/mail_word) `encode` | 500 subjects in many scripts | `email-encoding` 0.4.4 | 149 µs | 139 µs | 1.07 |
| [`maxminddb`](../pkgs/maxminddb) `lookup` | 1,000 addresses, 200 networks | `maxminddb` 0.34.1 | 96.8 µs | 82.0 µs | 1.18 |
| [`min_max_heap`](../pkgs/min_max_heap) `build` | Heap order for 10,000 numbers | `min-max-heap` 1.3.0 | 105 µs | 99.4 µs | 1.06 |
| [`min_max_heap`](../pkgs/min_max_heap) `push_pop` | Push 5,000 and pop from both ends | `min-max-heap` 1.3.0 | 477 µs | 298 µs | 1.60 |
| [`multibase`](../pkgs/multibase) `base32` | Encode 64 KiB | `multibase` 0.9.3 | 54.0 µs | 27.4 µs | 1.97 |
| [`multibase`](../pkgs/multibase) `base32_decode` | Decode 102 KiB of text | `multibase` 0.9.3 | 72.9 µs | 26.0 µs | 2.80 |
| [`multibase`](../pkgs/multibase) `base62` | 1,000 numbers | `base62` 2.3.0 | 43.6 µs | 20.6 µs | 2.12 |
| [`multibase`](../pkgs/multibase) `varint` | Write and read 10,000 numbers | `unsigned-varint` 0.8.0 | 137 µs | 102 µs | 1.35 |
| [`multipart`](../pkgs/multipart) `parse` | 10 files, 64 KiB in all | `multer` 3.1.0 | 20.5 µs | 12.2 µs | 1.67 |
| [`murmur3`](../pkgs/murmur3) `128` | 64 KiB | `murmur3` 0.6.1 | 11.4 µs | 10.6 µs | 1.08 |
| [`murmur3`](../pkgs/murmur3) `32` | 64 KiB | `murmur3` 0.6.1 | 22.4 µs | 22.3 µs | 1.00 |
| [`nanoid`](../pkgs/nanoid) `generate` | 1,000 identifiers of 21 letters | `nanoid` 0.5.0 | 66.3 µs | 33.8 µs | 1.96 |
| [`natord`](../pkgs/natord) `sort` | Sort 1,000 file names | `natord` 1.0.9 | 610 µs | 373 µs | 1.63 |
| [`ndarray`](../pkgs/ndarray) `dot` | Multiply 64 x 64 matrices | `ndarray` 0.17.2 | 18.7 µs | 17.6 µs | 1.06 |
| [`ndarray`](../pkgs/ndarray) `fold_axis` | Sum the columns of a 256 x 256 array | `ndarray` 0.17.2 | 10.8 µs | 8.62 µs | 1.25 |
| [`nested_query`](../pkgs/nested_query) `parse` | 200 queries | `serde_qs` 1.1.3 | 579 µs | 477 µs | 1.21 |
| [`normalization`](../pkgs/normalization) `nfc` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 1.16 ms | 637 µs | 1.83 |
| [`normalization`](../pkgs/normalization) `nfd` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 827 µs | 636 µs | 1.30 |
| [`normalization`](../pkgs/normalization) `nfkc_ascii` | 64 KiB of ASCII text | `unicode-normalization` 0.1.26 | 1.37 ms | 322 µs | 4.26 |
| [`num_format`](../pkgs/num_format) `integer` | 2,000 numbers | `num-format` 0.4.4 | 146 µs | 122 µs | 1.20 |
| [`ogg`](../pkgs/ogg) `read` | 200 packets, 120 KiB | `ogg` 0.9.2 | 334 µs | 119 µs | 2.82 |
| [`ogg`](../pkgs/ogg) `write` | 200 packets, 120 KiB | `ogg` 0.9.2 | 329 µs | 112 µs | 2.95 |
| [`ordered_multimap`](../pkgs/ordered_multimap) `build` | Append 5,000 values under 1,000 keys | `ordered-multimap` 0.7.3 | 298 µs | 119 µs | 2.51 |
| [`ordered_multimap`](../pkgs/ordered_multimap) `read` | All values of 1,000 keys, then of the whole map | `ordered-multimap` 0.7.3 | 81.7 µs | 68.4 µs | 1.19 |
| [`ordered_multimap`](../pkgs/ordered_multimap) `remove` | Build, then remove 500 keys | `ordered-multimap` 0.7.3 | 372 µs | 201 µs | 1.85 |
| [`otp`](../pkgs/otp) `totp` | 500 codes with SHA-1 | `totp-rs` 6.0.0 | 274 µs | 197 µs | 1.39 |
| [`permutation`](../pkgs/permutation) `apply` | Move 5,000 numbers to an order and back | `permutation` 0.4.1 | 44.7 µs | 45.5 µs | 0.98 |
| [`permutation`](../pkgs/permutation) `sort` | The order that sorts 5,000 numbers | `permutation` 0.4.1 | 141 µs | 68.0 µs | 2.07 |
| [`persistent`](../pkgs/persistent) `map` | Insert 5,000 entries keeping every version, read them from the last | `rpds` 1.2.1 | 5.43 ms | 1.07 ms | 5.06 |
| [`persistent`](../pkgs/persistent) `sorted` | Insert 5,000 entries in order of keys, keeping every version | `rpds` 1.2.1 | 11.9 ms | 2.21 ms | 5.38 |
| [`persistent`](../pkgs/persistent) `vector` | Push 5,000 items and change each, keeping every version | `rpds` 1.2.1 | 10.3 ms | 930 µs | 11.08 |
| [`plist`](../pkgs/plist) `parse_binary` | 300 records | `plist` 1.11.0 | 907 µs | 1.09 ms | 0.83 |
| [`plist`](../pkgs/plist) `parse_xml` | 300 records | `plist` 1.11.0 | 2.25 ms | 2.17 ms | 1.04 |
| [`plist`](../pkgs/plist) `write_binary` | 300 records | `plist` 1.11.0 | 623 µs | 481 µs | 1.29 |
| [`pretty`](../pkgs/pretty) `render` | Nested calls, 100 columns | `pretty` 0.12.5 | 5.95 ms | 8.22 ms | 0.72 |
| [`pretty_hex`](../pkgs/pretty_hex) `dump` | 16 KiB | `pretty-hex` 0.5.2 | 708 µs | 455 µs | 1.55 |
| [`primes`](../pkgs/primes) `is_prime` | 1,000 odd numbers of 56 bits | `primal-check` 0.3.4 | 3.60 ms | 218 µs | 16.49 |
| [`priority_queue`](../pkgs/priority_queue) `push_pop` | Push 5,000 items, raise each, pop them all | `priority-queue` 2.7.0 | 1.16 ms | 1.19 ms | 0.98 |
| [`public_suffix`](../pkgs/public_suffix) `domain` | 1,000 names | `publicsuffix` 2.3.0 | 87.1 µs | 81.2 µs | 1.07 |
| [`public_suffix`](../pkgs/public_suffix) `parse` | 1,700 rules | `publicsuffix` 2.3.0 | 966 µs | 468 µs | 2.06 |
| [`quoted_printable`](../pkgs/quoted_printable) `decode` | 64 KiB of UTF-8 text, encoded | `quoted_printable` 0.5.2 | 674 µs | 375 µs | 1.80 |
| [`quoted_printable`](../pkgs/quoted_printable) `encode` | 64 KiB of UTF-8 text | `quoted_printable` 0.5.2 | 633 µs | 402 µs | 1.58 |
| [`rangemap`](../pkgs/rangemap) `insert` | Insert 2,000 ranges, look up 2,000 keys | `rangemap` 1.10.0 | 871 µs | 867 µs | 1.00 |
| [`ranked_set`](../pkgs/ranked_set) `insert` | Insert 5,000 items, find each by value and by position | `skiplist` 2.0.1 | 3.28 ms | 1.21 ms | 2.70 |
| [`resolv_conf`](../pkgs/resolv_conf) `parse` | One file of 12 lines | `resolv-conf` 0.7.6 | 1.16 µs | 960 ns | 1.21 |
| [`ripemd`](../pkgs/ripemd) `hash` | RIPEMD-160 of 64 KiB | `ripemd` 0.2.0 | 256 µs | 244 µs | 1.05 |
| [`rlp`](../pkgs/rlp) `decode` | 500 lists of 9 values | `rlp` 0.6.1 | 447 µs | 382 µs | 1.17 |
| [`rlp`](../pkgs/rlp) `encode` | 500 lists of 9 values | `rlp` 0.6.1 | 116 µs | 75.0 µs | 1.55 |
| [`rng`](../pkgs/rng) `pcg64` | 10,000 numbers | `rand_pcg` 0.10.3 | 19.6 µs | 19.6 µs | 1.00 |
| [`rng`](../pkgs/rng) `xoshiro256` | 10,000 numbers | `rand_xoshiro` 0.8.2 | 13.6 µs | 13.7 µs | 0.99 |
| [`robust`](../pkgs/robust) `orient2d` | 10,000 triangles, half of them almost flat | `robust` 1.2.0 | 224 µs | 113 µs | 1.99 |
| [`roff`](../pkgs/roff) `render` | 2,000 pieces of text | `roff` 1.1.1 | 503 µs | 99.8 µs | 5.04 |
| [`ron`](../pkgs/ron) `parse` | 300 records | `ron` 0.12.3 | 1.91 ms | 594 µs | 3.22 |
| [`ron`](../pkgs/ron) `print` | 300 records | `ron` 0.12.3 | 618 µs | 482 µs | 1.28 |
| [`rope`](../pkgs/rope) `edit` | 1,000 insertions and removals in 64 KiB | `ropey` 1.6.1 | 298 µs | 229 µs | 1.30 |
| [`rope`](../pkgs/rope) `lines` | Read 500 lines and their positions in 64 KiB | `ropey` 1.6.1 | 321 µs | 180 µs | 1.78 |
| [`rtree`](../pkgs/rtree) `bulk` | Build a tree of 5,000 points | `rstar` 0.14.0 | 875 µs | 705 µs | 1.24 |
| [`rtree`](../pkgs/rtree) `insert` | Insert 1,000 points one by one | `rstar` 0.14.0 | 839 µs | 451 µs | 1.86 |
| [`rtree`](../pkgs/rtree) `search` | 200 rectangles and 200 nearest points among 5,000 | `rstar` 0.14.0 | 375 µs | 384 µs | 0.98 |
| [`salsa20`](../pkgs/salsa20) `secretbox` | XSalsa20-Poly1305 of 64 KiB | `crypto_secretbox` 0.1.1 | 150 µs | 65.1 µs | 2.30 |
| [`salsa20`](../pkgs/salsa20) `stream` | 64 KiB | `salsa20` 0.11.0 | 119 µs | 37.8 µs | 3.14 |
| [`scale`](../pkgs/scale) `read` | 1,000 records | `parity-scale-codec` 3.8.0 | 227 µs | 204 µs | 1.12 |
| [`scale`](../pkgs/scale) `write` | 1,000 records | `parity-scale-codec` 3.8.0 | 85.4 µs | 65.8 µs | 1.30 |
| [`seahash`](../pkgs/seahash) `hash` | 64 KiB | `seahash` 4.1.0 | 13.7 µs | 13.7 µs | 1.00 |
| [`security`](../pkgs/security) `level` | 500 names | `unicode-security` 0.1.3 | 163 µs | 154 µs | 1.06 |
| [`security`](../pkgs/security) `skeleton` | 32 KiB in many scripts | `unicode-security` 0.1.3 | 1.48 ms | 1.01 ms | 1.46 |
| [`segment_tree`](../pkgs/segment_tree) `fenwick` | Add to 5,000 of 4,096 numbers, sum a prefix each time | `ac-library-rs` 0.2.0 | 94.7 µs | 114 µs | 0.83 |
| [`segment_tree`](../pkgs/segment_tree) `join` | Set 5,000 of 4,096 numbers, ask for the least of a range each time | `ac-library-rs` 0.2.0 | 360 µs | 323 µs | 1.11 |
| [`segment_tree`](../pkgs/segment_tree) `lazy` | 2,000 changes and queries of ranges of 4,096 numbers | `ac-library-rs` 0.2.0 | 983 µs | 1.27 ms | 0.78 |
| [`segmentation`](../pkgs/segmentation) `sentences` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 865 µs | 643 µs | 1.35 |
| [`segmentation`](../pkgs/segmentation) `words` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 987 µs | 544 µs | 1.81 |
| [`segmentation`](../pkgs/segmentation) `words_ascii` | 64 KiB of ASCII text | `unicode-segmentation` 1.14.0 | 433 µs | 425 µs | 1.02 |
| [`selectors`](../pkgs/selectors) `select` | Four selectors on a page of 40 KiB | `scraper` 0.27.0 | 141 µs | 127 µs | 1.11 |
| [`shellexpand`](../pkgs/shellexpand) `expand` | 500 paths | `shellexpand` 3.1.2 | 95.1 µs | 93.2 µs | 1.02 |
| [`shlex`](../pkgs/shlex) `join` | Quote and join 1,000 words | `shlex` 1.3.0 | 112 µs | 53.8 µs | 2.08 |
| [`shlex`](../pkgs/shlex) `split` | Split 1,000 quoted words | `shlex` 1.3.0 | 147 µs | 88.2 µs | 1.66 |
| [`slug`](../pkgs/slug) `slugify` | Titles in many scripts, 32 KiB in all | `slug` 0.1.6 | 180 µs | 207 µs | 0.87 |
| [`smallvec`](../pkgs/smallvec) `push` | Fill 2,000 lists of 4 numbers without the heap | `smallvec` 1.16.7 | 18.5 µs | 20.2 µs | 0.91 |
| [`smallvec`](../pkgs/smallvec) `spill` | Fill 1,000 lists of 8 numbers, 4 of them without the heap | `smallvec` 1.16.7 | 32.9 µs | 48.1 µs | 0.68 |
| [`smawk`](../pkgs/smawk) `online` | Online column minima of 2,000 columns | `smawk` 0.3.3 | 125 µs | 140 µs | 0.89 |
| [`sourcemap`](../pkgs/sourcemap) `lookup` | 1,000 places among 3,000 mappings | `sourcemap` 9.3.2 | 63.7 µs | 44.0 µs | 1.45 |
| [`sourcemap`](../pkgs/sourcemap) `parse` | 3,000 mappings | `sourcemap` 9.3.2 | 224 µs | 118 µs | 1.90 |
| [`spdx`](../pkgs/spdx) `allows` | Parse and decide 500 expressions | `spdx` 0.13.8 | 249 µs | 210 µs | 1.19 |
| [`stats`](../pkgs/stats) `gamma_p` | 1,000 values | `statrs` 0.19.1 | 142 µs | 142 µs | 1.00 |
| [`stats`](../pkgs/stats) `normal_cdf` | 2,000 values | `statrs` 0.19.1 | 45.4 µs | 28.9 µs | 1.57 |
| [`stats`](../pkgs/stats) `student_quantile` | 200 values | `statrs` 0.19.1 | 217 µs | 198 µs | 1.09 |
| [`stemmer`](../pkgs/stemmer) `english` | 5,000 words | `rust-stemmers` 1.2.0 | 1.62 ms | 1.21 ms | 1.34 |
| [`stringprep`](../pkgs/stringprep) `saslprep` | 1,000 names in many scripts | `stringprep` 0.1.5 | 223 µs | 238 µs | 0.94 |
| [`strsim`](../pkgs/strsim) `damerau` | Damerau-Levenshtein, 200 pairs of names | `strsim` 0.11.1 | 732 µs | 312 µs | 2.34 |
| [`strsim`](../pkgs/strsim) `jaro_winkler` | 200 pairs of names | `strsim` 0.11.1 | 264 µs | 114 µs | 2.30 |
| [`strsim`](../pkgs/strsim) `levenshtein` | 200 pairs of names | `strsim` 0.11.1 | 191 µs | 134 µs | 1.42 |
| [`structured_fields`](../pkgs/structured_fields) `dictionary` | 500 headers | `sfv` 0.17.0 | 1.22 ms | 1.00 ms | 1.22 |
| [`succinct`](../pkgs/succinct) `elias_fano` | Pack 10,000 rising numbers, read them, find 5,000 others | `sucds` 0.11.0 | 1.04 ms | 463 µs | 2.25 |
| [`succinct`](../pkgs/succinct) `rank_select` | 10,000 ranks and selects in 256 K bits | `sucds` 0.11.0 | 265 µs | 219 µs | 1.21 |
| [`succinct`](../pkgs/succinct) `wavelet` | Ranks, selects and medians in 10,000 numbers | `sucds` 0.11.0 | 1.18 ms | 1.19 ms | 0.99 |
| [`suffix_array`](../pkgs/suffix_array) `sort` | Sort the suffixes of a text of 100 KB | `divsufsort` 2.0.0 | 4.87 ms | 4.08 ms | 1.19 |
| [`terminfo`](../pkgs/terminfo) `expand` | Move the cursor 200 times, set 200 colours | `terminfo` 0.9.0 | 173 µs | 78.6 µs | 2.19 |
| [`terminfo`](../pkgs/terminfo) `parse` | One entry with 133 strings | `terminfo` 0.9.0 | 35.2 µs | 14.1 µs | 2.50 |
| [`textwrap`](../pkgs/textwrap) `first_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 1.16 ms | 853 µs | 1.36 |
| [`textwrap`](../pkgs/textwrap) `optimal_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 3.94 ms | 2.30 ms | 1.71 |
| [`tiff`](../pkgs/tiff) `read` | 200 x 200 pixels in RGB, LZW | `tiff` 0.11.3 | 1.05 ms | 809 µs | 1.30 |
| [`tinytemplate`](../pkgs/tinytemplate) `render` | A table of 200 rows | `tinytemplate` 1.2.1 | 121 µs | 104 µs | 1.17 |
| [`tree`](../pkgs/tree) `show` | 1,000 nodes | `termtree` 1.0.0 | 74.4 µs | 47.4 µs | 1.57 |
| [`truncate`](../pkgs/truncate) `end` | 1,000 names to 12 columns | `unicode-truncate` 2.0.1 | 120 µs | 125 µs | 0.96 |
| [`ttf`](../pkgs/ttf) `outline` | Outlines of 200 characters | `ttf-parser` 0.25.1 | 134 µs | 146 µs | 0.92 |
| [`twofish`](../pkgs/twofish) `cbc` | Twofish-256-CBC of 64 KiB | `twofish` 0.8.0 | 29.9 ms | 525 µs | 56.90 |
| [`ucd`](../pkgs/ucd) `identifiers` | Which characters of 64 KiB can start or continue a name | `unicode-ident` 1.0.27 | 185 µs | 304 µs | 0.61 |
| [`ucd`](../pkgs/ucd) `script` | The script of each character in 64 KiB | `unicode-script` 0.5.9 | 1.31 ms | 277 µs | 4.74 |
| [`ulid`](../pkgs/ulid) `format` | 1,000 identifiers | `ulid` 3.0.0 | 58.4 µs | 44.6 µs | 1.31 |
| [`ulid`](../pkgs/ulid) `parse` | 1,000 identifiers | `ulid` 3.0.0 | 20.6 µs | 17.4 µs | 1.18 |
| [`unescaper`](../pkgs/unescaper) `unescape` | 64 KiB with an escape in most sentences | `unescaper` 0.2.0 | 406 µs | 98.1 µs | 4.13 |
| [`union_find`](../pkgs/union_find) `union` | 10,000 unions of 10,000 keys, then find each | `ena` 0.14.4 | 396 µs | 377 µs | 1.05 |
| [`unit_prefix`](../pkgs/unit_prefix) `decimal` | 10,000 numbers | `unit-prefix` 0.5.2 | 107 µs | 106 µs | 1.01 |
| [`version`](../pkgs/version) `compare` | 1,000 pairs | `version-compare` 0.2.2 | 191 µs | 50.1 µs | 3.80 |
| [`wildmatch`](../pkgs/wildmatch) `matches` | Two patterns against 1,000 names | `wildmatch` 2.7.0 | 182 µs | 126 µs | 1.44 |
| [`winnow`](../pkgs/winnow) `sum` | Evaluate 16 KiB of nested sums | `winnow` 1.0.5 | 114 µs | 101 µs | 1.13 |
| [`y4m`](../pkgs/y4m) `copy` | Read and write 20 frames of 160 x 120 | `y4m` 0.8.0 | 89.8 µs | 79.6 µs | 1.13 |
| [`z85`](../pkgs/z85) `decode` | 80 KiB of text | `z85` 3.0.7 | 165 µs | 86.4 µs | 1.91 |
| [`z85`](../pkgs/z85) `encode` | 64 KiB | `z85` 3.0.7 | 92.8 µs | 87.0 µs | 1.07 |
| [`zerotrie`](../pkgs/zerotrie) `build` | Build a trie of 4,000 paths | `zerotrie` 0.2.5 | 5.53 ms | 1.82 ms | 3.04 |
| [`zerotrie`](../pkgs/zerotrie) `get` | Look up 4,000 paths | `zerotrie` 0.2.5 | 722 µs | 798 µs | 0.90 |
| [`zopfli`](../pkgs/zopfli) `deflate` | 8 KiB of text, 5 iterations | `zopfli` 0.8.4 | 27.9 ms | 28.0 ms | 1.00 |
<!-- /results -->

## What made ports slow, and what fixed them

In the first measurement, 68 scenes took more than twice as long as the crate, and the median ratio was 0.78. Now it is 7 scenes, all of them AES, and the median is 1.25. The instructions each function executes were counted with Valgrind, and the code was read. Most of the slow ones had one of these causes. The numbers are the ratios before and after the change, so they can differ a little from the table above, which was measured later.

| Cause | Scenes | Change |
| --- | --- | --- |
| Copied the rest of the input for every token, so that the time grew with the square of its length | `winnow.sum` 0.06 → 1.05, `segmentation.words` 0.36 → 1.72, `ron.parse` 0.25 → 3.5 | Search from a position, or borrow the bytes |
| Built, copied or searched the same table for every call | `bip39.encode` 0.04 → 2.3, `fax.decode` 0.24 → 2.7, `stemmer.english` 0.14 → 1.32, `cvss.score` 0.24 → 2.9, `spdx.allows` 0.31 → 1.26 | Constants computed by the compiler, with numbers in place of texts |
| Wrote one byte or one character at a time | `z85.encode` 0.21 → 1.17, `z85.decode` 0.10 → 1.27, `multibase.base32` 0.13 → 1.77, `multibase.base32_decode` 0.08 → 1.89, `ulid.format` 0.12 → 1.23, `num_format.integer` 0.27 → 0.96, `encoding.latin_decode` 0.09 → 1.03, `data_url.parse` 0.19 → 10, `mail.parse` 0.25 → 1.34 | Whole runs or groups at once, into space reserved before |
| Counted, compared or multiplied one element at a time | `rope.edit` 0.007 → 1.40, `rope.lines` 0.06 → 2.0, `ndarray.dot` 0.05 → 1.09, `interner.intern` 0.40 → 1.03 | SIMD, and an order that follows the memory |
| Copied nodes, and looked at all of them | `rtree.insert` 0.08 → 2.2, `rtree.bulk` 0.38 → 1.28, `rtree.search` 0.46 → 1.86, `atlas.allocate` 0.28 → 1.19, `pretty.render` 0.63 → 1.03 | Children kept in place, and only those that can matter are looked at |
| Took the smallest possible steps through codes, checksums and letters | `crc.32` 0.98 → 4.1, `ogg.read` 0.96 → 3.1, `ogg.write` 0.98 → 3.3, `heck.snake` 0.96 → 2.8, `bzip2.decompress` 0.82 → 1.13 | Tables for several bits or bytes at once, and a way of its own for ASCII |
| Prepared or read things before it was known that they matter | `maxminddb.lookup` 0.35 → 1.09, `selectors.select` 0.64 → 1.15, `public_suffix.domain` 0.76 → 1.03, `demangle.demangle` 0.86 → 1.06 | Look first, then copy. Skip the parts of a record that nobody asked for |
| Kept the position of a writer in memory | `borsh.write` 0.32 → 0.84, `bincode.write` 0.53 → 0.84, `bincode.postcard` 0.87 → 1.83 | Small methods that are always inlined, a step that grows the buffer without seeing the writer, and several numbers in one write |
| Decided letter by letter with comparisons that random data makes hard to guess | `sourcemap.parse` 0.90 → 2.0, `json_comments.strip` 0.58 → 2.3, `cesu8.decode` 0.65 → 4.8, `bzip2.compress` 0.85 → 1.12 | A table with one entry per byte, blocks without special bytes at once, and sums in place of jumps |
| Copied values, or reserved lists, only to look at them | `email.parse` 0.95 → 3.2, `terminfo.expand` 0.83 → 2.3, `strsim.damerau` 0.74 → 2.3, `ttf.outline` 0.77 → 1.00, `textwrap.first_fit` 0.85 → 1.22, `demangle.demangle` 0.87 → 1.27 | Numbers that say where the value is, views, and one list in place of several |
| Went over the same memory again and again | `ndarray.fold_axis` 0.79 → 1.33, `rangemap.insert` 0.91 → 1.02, `smawk.online` 0.82 → 0.91 | Four levels in one pass, an entry overwritten in place, work space made once by the caller |
| Took the exact but long way for every value | `robust.orient2d` 0.13 → 2.0, `ddsketch.add` 0.49 → 1.10, `stats.student_quantile` 0.24 → 1.08, `stats.normal_cdf` 0.65 → 1.34 | A short way that settles nearly all cases first |
| Computed AES one block at a time, bit by bit | `cipher.ccm` 0.21 → 0.26, `aes.ctr` 0.001 → 0.13, `cipher.cbc_decrypt` 0.001 → 0.24, `cipher.cbc_encrypt` 0.004 → 0.17, `cipher.cmac` 0.003 → 0.16, `gcm_siv.seal` 0.001 → 0.18 | 16 blocks at once in bit planes, or table lookups within a SIMD register. CCM encrypts the block of the checksum and the one of the key stream together |

[The guide to Blood](../docs/using-blood.md#what-brought-the-ports-up-to-the-crates) lists what to write instead of what, with the gain of each.

Four scenes were changed as well, because the Blood side did more work than the Rust side: `css.parse` copied the body of each rule, `nanoid.generate` filled its buffer one byte at a time, the sums in `ndarray.fold_axis` checked for overflow, and `ucd.identifiers` counted with branches.

Three more use a function that was added to the port for this. `maxminddb.lookup` calls `lookup_path`, which reads one field, and the crate its `decode_path`, which does the same. `borsh.write` and `scale.write` use `Writer` in place of the functions that append to a `Vec<u8>`, and `borsh.write` writes each list of numbers with `u16s`. With the functions they used before, their ratios were 0.35, 0.32 and 0.85. The function with which both sides add up their results is now always inlined, as it is in Rust. Before, some scenes with very short steps measured that call.

## Why some are still slower

- **`aes` and what is built on it** (`cipher`, `gcm_siv`). The crate uses the AES instructions of the processor. Blood gives these only to its own standard library, so the port has to compute the rounds with ordinary SIMD. It never looks up a table at a place that depends on the key. Where each block needs the result of the one before, as in CBC encryption and CMAC, blocks can't be computed side by side either.
- **`borsh.write`, `bincode.write`.** Every value checks whether there is room, and the lengths of the texts are random, so the processor often guesses the next branch wrong.
- **`json_schema`.** The port counts its steps so that a schema can't run for ever, and `std.json` keeps numbers as text until they are compared.
- **`ucd.identifiers`, `complex.exp`.** Most of the time is in `str.chars`, `exp` and `sin_cos` of the standard library.
- **`litemap.insert`.** Everything behind the new pair has to move. The standard library moves many elements at once only for types that are `Copy`, so the port moves them one by one.
- **`segment_tree`.** Each step up or down the tree is a few additions, and Blood checks each of them for overflow, and each place for the bounds.
- **`smallvec`, `langid`.** No single place stands out. These are short operations, where a check of the bounds or a value read back from memory already shows.

## Why some are faster

- `twofish` first prepares tables that depend on the key. The crate computes every byte again.
- `bimap` in Rust uses the maps of the standard library, whose SipHash resists chosen keys but is slow for small numbers.
- `persistent` keeps the parts of all versions together in a few lists. The crate allocates each part on its own and counts the references to it.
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
