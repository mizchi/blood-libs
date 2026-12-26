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
242 scenes from 148 packages. The port is more than 1.1 times as fast in 156, about the same in 57, and slower in 29, of which 5 are more than 5 times slower. The median ratio is 1.31.

| Package and scene | What is measured | Original | Its time | Port | Ratio |
| --- | --- | --- | ---: | ---: | ---: |
| [`aes`](../pkgs/aes) `ctr` | AES-128-CTR of 64 KiB | `aes` 0.9.4 | 7.71 µs | 65.4 µs | 0.12 |
| [`aho_corasick`](../pkgs/aho_corasick) `build` | Build a finder for 4,000 paths | `daachorse` 5.1.0 | 5.71 ms | 5.27 ms | 1.08 |
| [`aho_corasick`](../pkgs/aho_corasick) `chars` | Find 500 words in 100 KB of Japanese | `daachorse` 5.1.0 | 265 µs | 289 µs | 0.92 |
| [`aho_corasick`](../pkgs/aho_corasick) `find` | Find 500 words in 100 KB of English | `daachorse` 5.1.0 | 376 µs | 422 µs | 0.89 |
| [`aho_corasick`](../pkgs/aho_corasick) `rare` | Find 20 rare words in 100 KB of English | `daachorse` 5.1.0 | 49.4 µs | 38.4 µs | 1.29 |
| [`approx`](../pkgs/approx) `near` | Compare 5,000 pairs | `approx` 0.5.1 | 9.86 µs | 8.21 µs | 1.20 |
| [`arraydeque`](../pkgs/arraydeque) `queue` | 10,000 pushes and pops at both ends | `arraydeque` 0.5.1 | 61.0 µs | 66.0 µs | 0.92 |
| [`atlas`](../pkgs/atlas) `allocate` | Place 500 rectangles in 1024 x 1024 | `etagere` 0.3.1 | 13.4 µs | 9.92 µs | 1.35 |
| [`bech32`](../pkgs/bech32) `decode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 89.3 µs | 43.3 µs | 2.06 |
| [`bech32`](../pkgs/bech32) `encode` | 200 keys of 32 bytes | `bech32` 0.12.0 | 64.5 µs | 29.3 µs | 2.20 |
| [`bidi`](../pkgs/bidi) `levels` | 64 KiB of Hebrew, Arabic and English | `unicode-bidi` 0.3.18 | 2.36 ms | 1.28 ms | 1.85 |
| [`bimap`](../pkgs/bimap) `insert` | Insert 5,000 pairs, look each up both ways | `bimap` 0.6.3 | 744 µs | 93.0 µs | 8.00 |
| [`bincode`](../pkgs/bincode) `postcard` | Write 1,000 records | `postcard` 1.2.0 | 35.9 µs | 19.4 µs | 1.85 |
| [`bincode`](../pkgs/bincode) `read` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 82.8 µs | 59.4 µs | 1.39 |
| [`bincode`](../pkgs/bincode) `write` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 15.0 µs | 16.1 µs | 0.93 |
| [`bip39`](../pkgs/bip39) `encode` | 200 phrases of 24 words | `bip39` 3.0.0 | 108 µs | 24.3 µs | 4.45 |
| [`bip39`](../pkgs/bip39) `seed` | One seed, 2,048 rounds of HMAC-SHA-512 | `bip39` 3.0.0 | 826 µs | 762 µs | 1.08 |
| [`bit_packing`](../pkgs/bit_packing) `pack` | Pack 10,240 numbers in rising order | `bitpacking` 0.9.3 | 2.86 µs | 2.72 µs | 1.05 |
| [`bit_packing`](../pkgs/bit_packing) `unpack` | Unpack 10,240 numbers in rising order | `bitpacking` 0.9.3 | 2.26 µs | 2.00 µs | 1.13 |
| [`bit_vec`](../pkgs/bit_vec) `logic` | Or, and, xor and count of 100,000 bits | `bit-vec` 0.8.0 | 1.47 µs | 1.16 µs | 1.27 |
| [`bit_vec`](../pkgs/bit_vec) `push` | Push 20,000 bits and set 5,000 | `bit-vec` 0.8.0 | 39.1 µs | 21.2 µs | 1.85 |
| [`bit_vec`](../pkgs/bit_vec) `read` | Read 100,000 bits one by one | `bit-vec` 0.8.0 | 61.0 µs | 56.9 µs | 1.07 |
| [`blowfish`](../pkgs/blowfish) `bcrypt` | bcrypt with cost 5 | `bcrypt` 0.19.3 | 1.74 ms | 1.77 ms | 0.98 |
| [`blowfish`](../pkgs/blowfish) `cbc` | Blowfish-CBC of 64 KiB | `blowfish` 0.10.0 | 484 µs | 476 µs | 1.02 |
| [`bm25`](../pkgs/bm25) `search` | 20 searches among 300 documents | `bm25` 2.3.2 | 1.92 ms | 650 µs | 2.95 |
| [`borsh`](../pkgs/borsh) `read` | 1,000 records | `borsh` 1.9.0 | 77.8 µs | 29.9 µs | 2.60 |
| [`borsh`](../pkgs/borsh) `write` | 1,000 records | `borsh` 1.9.0 | 7.66 µs | 9.49 µs | 0.81 |
| [`bs58`](../pkgs/bs58) `decode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 68.2 µs | 19.8 µs | 3.43 |
| [`bs58`](../pkgs/bs58) `encode` | 200 keys of 32 bytes | `bs58` 0.5.1 | 145 µs | 94.1 µs | 1.54 |
| [`bson`](../pkgs/bson) `decode` | 300 records | `bson` 3.1.0 | 464 µs | 161 µs | 2.88 |
| [`bson`](../pkgs/bson) `encode` | 300 records | `bson` 3.1.0 | 48.0 µs | 41.5 µs | 1.16 |
| [`bzip2`](../pkgs/bzip2) `compress` | 128 KiB of English text, level 9 | `bzip2` 0.6.1 | 7.40 ms | 5.66 ms | 1.31 |
| [`bzip2`](../pkgs/bzip2) `decompress` | 128 KiB of English text | `bzip2` 0.6.1 | 1.89 ms | 1.74 ms | 1.08 |
| [`caseless`](../pkgs/caseless) `compatibility` | Compare 8 KiB with its upper case | `caseless` 0.2.2 | 504 µs | 408 µs | 1.24 |
| [`caseless`](../pkgs/caseless) `fold` | 64 KiB in many scripts | `caseless` 0.2.2 | 468 µs | 382 µs | 1.23 |
| [`cassowary`](../pkgs/cassowary) `layout` | A row of 30 boxes, resized 20 times | `cassowary` 0.3.0 | 981 µs | 376 µs | 2.61 |
| [`cesu8`](../pkgs/cesu8) `decode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 107 µs | 23.4 µs | 4.55 |
| [`cesu8`](../pkgs/cesu8) `encode` | 64 KiB in many scripts | `cesu8` 1.1.0 | 117 µs | 65.9 µs | 1.77 |
| [`cfb`](../pkgs/cfb) `read` | 40 streams, 105 KiB | `cfb` 0.17.0 | 56.9 µs | 32.9 µs | 1.73 |
| [`cipher`](../pkgs/cipher) `cbc_decrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 7.92 µs | 85.1 µs | 0.09 |
| [`cipher`](../pkgs/cipher) `cbc_encrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 51.5 µs | 330 µs | 0.16 |
| [`cipher`](../pkgs/cipher) `ccm` | AES-128-CCM of 64 KiB | `ccm` 0.6.1 | 50.3 µs | 240 µs | 0.21 |
| [`cipher`](../pkgs/cipher) `cmac` | AES-128-CMAC of 64 KiB | `cmac` 0.8.0 | 34.8 µs | 217 µs | 0.16 |
| [`cipher`](../pkgs/cipher) `key_wrap` | Wrap 200 keys of 32 bytes | `aes-kw` 0.3.1 | 69.9 µs | 298 µs | 0.23 |
| [`cityhash`](../pkgs/cityhash) `128` | 64 KiB, version 1.1.0 | `cityhash-rs` 1.0.1 | 3.38 µs | 3.30 µs | 1.02 |
| [`cobs`](../pkgs/cobs) `decode` | 64 KiB | `cobs` 0.5.1 | 61.4 µs | 29.5 µs | 2.08 |
| [`cobs`](../pkgs/cobs) `encode` | 64 KiB | `cobs` 0.5.1 | 37.9 µs | 11.7 µs | 3.23 |
| [`color_quant`](../pkgs/color_quant) `learn` | 256 colours for 128 x 128 pixels | `color_quant` 1.1.0 | 1.00 ms | 742 µs | 1.35 |
| [`complex`](../pkgs/complex) `arithmetic` | 10,000 steps of z * w + c, then a division | `num-complex` 0.4.6 | 85.0 µs | 87.5 µs | 0.97 |
| [`complex`](../pkgs/complex) `exp` | exp and ln of 1,000 numbers | `num-complex` 0.4.6 | 44.3 µs | 52.2 µs | 0.85 |
| [`crc`](../pkgs/crc) `16` | CRC-16/XMODEM of 64 KiB | `crc` 3.4.0 | 154 µs | 35.4 µs | 4.35 |
| [`crc`](../pkgs/crc) `32` | CRC-32/ISO-HDLC of 64 KiB | `crc` 3.4.0 | 130 µs | 32.0 µs | 4.07 |
| [`css`](../pkgs/css) `parse` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 995 µs | 1.05 ms | 0.94 |
| [`css`](../pkgs/css) `tokenize` | 600 rules, 100 KiB | `cssparser` 0.37.0 | 965 µs | 626 µs | 1.54 |
| [`cvss`](../pkgs/cvss) `score` | 500 vectors | `cvss` 3.0.0 | 205 µs | 66.9 µs | 3.07 |
| [`data_url`](../pkgs/data_url) `parse` | 64 KiB in base64 | `data-url` 0.3.2 | 92.2 µs | 12.4 µs | 7.43 |
| [`ddsketch`](../pkgs/ddsketch) `add` | Add 10,000 numbers, read 4 quantiles | `sketches-ddsketch` 0.4.2 | 57.0 µs | 59.5 µs | 0.96 |
| [`demangle`](../pkgs/demangle) `demangle` | 1,000 symbols, old and new | `rustc-demangle` 0.1.28 | 314 µs | 229 µs | 1.37 |
| [`des`](../pkgs/des) `triple_cbc` | 3DES-CBC of 16 KiB | `des` 0.9.0 | 1.24 ms | 932 µs | 1.33 |
| [`deunicode`](../pkgs/deunicode) `ascii` | 64 KiB in many scripts | `deunicode` 1.6.2 | 230 µs | 167 µs | 1.38 |
| [`diagnostic`](../pkgs/diagnostic) `render` | One error with 3 labels in 40 lines | `annotate-snippets` 0.12.18 | 3.95 µs | 4.11 µs | 0.96 |
| [`distr`](../pkgs/distr) `gamma` | 10,000 numbers | `rand_distr` 0.6.0 | 45.3 µs | 51.6 µs | 0.88 |
| [`distr`](../pkgs/distr) `normal` | 10,000 numbers | `rand_distr` 0.6.0 | 20.4 µs | 20.5 µs | 1.00 |
| [`double_array`](../pkgs/double_array) `build` | Build a double array of 4,000 paths | `yada` 0.7.0 | 31.0 ms | 3.59 ms | 8.65 |
| [`double_array`](../pkgs/double_array) `get` | Look up 4,000 paths | `yada` 0.7.0 | 159 µs | 161 µs | 0.99 |
| [`double_array`](../pkgs/double_array) `prefixes` | Find the words at every place of 10 kB of text | `yada` 0.7.0 | 61.4 µs | 37.0 µs | 1.66 |
| [`ego_tree`](../pkgs/ego_tree) `build` | Append 5,000 nodes to parents all over the tree | `ego-tree` 0.11.1 | 56.7 µs | 69.7 µs | 0.81 |
| [`ego_tree`](../pkgs/ego_tree) `move` | Move 5,000 nodes under the root | `ego-tree` 0.11.1 | 37.0 µs | 37.6 µs | 0.98 |
| [`ego_tree`](../pkgs/ego_tree) `walk` | Visit 5,000 nodes in order | `ego-tree` 0.11.1 | 32.1 µs | 37.3 µs | 0.86 |
| [`email`](../pkgs/email) `parse` | 1,000 addresses | `email_address` 0.2.10 | 274 µs | 83.0 µs | 3.30 |
| [`encoding`](../pkgs/encoding) `latin_decode` | 64 KiB of windows-1252 | `encoding_rs` 0.8.44 | 20.7 µs | 18.6 µs | 1.11 |
| [`encoding`](../pkgs/encoding) `sjis_decode` | 48 KiB of Japanese in Shift_JIS | `encoding_rs` 0.8.44 | 113 µs | 82.1 µs | 1.38 |
| [`encoding`](../pkgs/encoding) `sjis_encode` | 64 KiB of Japanese to Shift_JIS | `encoding_rs` 0.8.44 | 630 µs | 152 µs | 4.15 |
| [`fax`](../pkgs/fax) `decode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 746 µs | 296 µs | 2.52 |
| [`fax`](../pkgs/fax) `encode` | 512 x 400 pixels, Group 4 | `fax` 0.2.7 | 745 µs | 339 µs | 2.20 |
| [`fst`](../pkgs/fst) `build` | Build a map of 4,000 paths | `fst` 0.4.7 | 2.56 ms | 1.04 ms | 2.47 |
| [`fst`](../pkgs/fst) `fuzzy` | Find 5 words within 2 changes among 4,000 paths | `fst` 0.4.7 | 45.6 µs | 51.0 µs | 0.89 |
| [`fst`](../pkgs/fst) `get` | Look up 4,000 paths | `fst` 0.4.7 | 831 µs | 1.15 ms | 0.72 |
| [`fst`](../pkgs/fst) `stream` | Go through a map of 4,000 paths | `fst` 0.4.7 | 651 µs | 601 µs | 1.08 |
| [`fst`](../pkgs/fst) `union` | Merge three maps of 2,000 paths | `fst` 0.4.7 | 1.46 ms | 1.22 ms | 1.20 |
| [`fuse_filter`](../pkgs/fuse_filter) `build` | Build a filter of 50,000 numbers | `xorf` 0.13.0 | 938 µs | 1.12 ms | 0.84 |
| [`fuse_filter`](../pkgs/fuse_filter) `contains` | Ask for 50,000 numbers | `xorf` 0.13.0 | 127 µs | 126 µs | 1.01 |
| [`gcm_siv`](../pkgs/gcm_siv) `seal` | AES-256-GCM-SIV of 64 KiB | `aes-gcm-siv` 0.12.1 | 13.9 µs | 106 µs | 0.13 |
| [`graphql`](../pkgs/graphql) `parse` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 970 µs | 325 µs | 2.98 |
| [`graphql`](../pkgs/graphql) `print` | 150 queries, 30 KiB | `graphql-parser` 0.4.1 | 27.3 µs | 27.2 µs | 1.00 |
| [`grid`](../pkgs/grid) `insert` | Insert 20 columns and 20 rows, take 20 away | `grid` 0.18.0 | 327 µs | 321 µs | 1.02 |
| [`grid`](../pkgs/grid) `turn` | Turn a grid of 100 by 80 and flip it | `grid` 0.18.0 | 4.56 µs | 8.21 µs | 0.56 |
| [`half`](../pkgs/half) `from_f32` | 10,000 numbers to binary16 | `half` 2.7.1 | 9.94 µs | 10.2 µs | 0.97 |
| [`half`](../pkgs/half) `to_f32` | 10,000 numbers from binary16 | `half` 2.7.1 | 18.4 µs | 18.7 µs | 0.99 |
| [`handlebars`](../pkgs/handlebars) `render` | A table of 200 rows | `handlebars` 6.4.4 | 177 µs | 69.1 µs | 2.57 |
| [`hashbag`](../pkgs/hashbag) `count` | Count 10,000 numbers of 1,000 kinds | `hashbag` 0.1.13 | 99.7 µs | 48.7 µs | 2.05 |
| [`hashbag`](../pkgs/hashbag) `difference` | What one bag of 5,000 has more than another | `hashbag` 0.1.13 | 49.2 µs | 18.9 µs | 2.60 |
| [`hdr`](../pkgs/hdr) `encode` | Write a histogram of 10,000 values | `hdrhistogram` 7.6.0 | 4.10 µs | 3.57 µs | 1.15 |
| [`hdr`](../pkgs/hdr) `record` | Record 10,000 values, read 4 quantiles | `hdrhistogram` 7.6.0 | 31.1 µs | 22.5 µs | 1.38 |
| [`heck`](../pkgs/heck) `camel` | 1,000 names to UpperCamelCase | `heck` 0.5.0 | 389 µs | 103 µs | 3.76 |
| [`heck`](../pkgs/heck) `snake` | 1,000 names to snake_case | `heck` 0.5.0 | 379 µs | 113 µs | 3.36 |
| [`html_parser`](../pkgs/html_parser) `parse` | A page of 40 KiB | `html5ever` 0.39.0 | 684 µs | 325 µs | 2.11 |
| [`http_auth`](../pkgs/http_auth) `parse` | 500 headers | `http-auth` 0.1.10 | 808 µs | 328 µs | 2.46 |
| [`http_range`](../pkgs/http_range) `parse` | 1,000 headers | `http-range-header` 0.4.2 | 98.5 µs | 91.2 µs | 1.08 |
| [`humantime`](../pkgs/humantime) `format` | 1,000 durations | `humantime` 2.4.0 | 242 µs | 191 µs | 1.27 |
| [`humantime`](../pkgs/humantime) `parse` | 1,000 durations | `humantime` 2.4.0 | 57.1 µs | 52.7 µs | 1.08 |
| [`inflector`](../pkgs/inflector) `plural` | 1,000 words | `Inflector` 0.11.4 | 854 µs | 335 µs | 2.55 |
| [`inflector`](../pkgs/inflector) `table_case` | 1,000 names | `Inflector` 0.11.4 | 1.04 ms | 506 µs | 2.06 |
| [`ini`](../pkgs/ini) `parse` | 2,000 entries in 100 sections | `rust-ini` 0.21.3 | 654 µs | 321 µs | 2.04 |
| [`interner`](../pkgs/interner) `intern` | 10,000 words, 1,000 of them different | `string-interner` 0.20.0 | 112 µs | 105 µs | 1.07 |
| [`interval_tree`](../pkgs/interval_tree) `build` | Build a tree of 5,000 intervals | `sif-itree` 0.4.1 | 74.4 µs | 89.7 µs | 0.83 |
| [`interval_tree`](../pkgs/interval_tree) `query` | 2,000 queries of 5,000 intervals | `sif-itree` 0.4.1 | 180 µs | 242 µs | 0.74 |
| [`iri`](../pkgs/iri) `parse` | 500 addresses, normalized | `iri-string` 0.7.16 | 252 µs | 243 µs | 1.04 |
| [`iso8601`](../pkgs/iso8601) `parse` | 1,000 moments | `ixdtf` 0.6.7 | 27.2 µs | 29.9 µs | 0.91 |
| [`itertools`](../pkgs/itertools) `combinations` | 4 out of 24 items, 10,626 combinations | `itertools` 0.14.0 | 117 µs | 50.9 µs | 2.31 |
| [`itertools`](../pkgs/itertools) `kmerge` | Merge 64 sorted lists of 128 numbers | `itertools` 0.14.0 | 178 µs | 196 µs | 0.91 |
| [`itertools`](../pkgs/itertools) `unique` | Unique values of 10,000 numbers | `itertools` 0.14.0 | 169 µs | 83.7 µs | 2.02 |
| [`js_number`](../pkgs/js_number) `format` | 10,000 numbers | `ryu-js` 1.0.4 | 525 µs | 312 µs | 1.68 |
| [`json5`](../pkgs/json5) `parse` | 90 KiB with comments | `json5` 1.3.8 | 521 µs | 402 µs | 1.30 |
| [`json5`](../pkgs/json5) `print` | 300 records | `json5` 1.3.8 | 503 µs | 167 µs | 3.01 |
| [`json_canonical`](../pkgs/json_canonical) `print` | 300 records | `serde_json_canonicalizer` 0.4.1 | 536 µs | 123 µs | 4.35 |
| [`json_comments`](../pkgs/json_comments) `strip` | 90 KiB with comments | `json-strip-comments` 3.1.3 | 77.2 µs | 28.1 µs | 2.75 |
| [`json_patch`](../pkgs/json_patch) `apply` | 600 changes to 200 records | `json-patch` 4.2.0 | 244 µs | 188 µs | 1.30 |
| [`json_patch`](../pkgs/json_patch) `merge` | One object of 200 members onto another | `json-patch` 4.2.0 | 35.1 µs | 30.8 µs | 1.14 |
| [`json_schema`](../pkgs/json_schema) `accepts` | 300 records | `jsonschema` 0.46.10 | 38.1 µs | 63.5 µs | 0.60 |
| [`jsonpath`](../pkgs/jsonpath) `query` | Three queries on 300 records | `jsonpath-rust` 1.0.13 | 433 µs | 69.8 µs | 6.21 |
| [`lab`](../pkgs/lab) `ciede2000` | 1,000 pairs of colours | `deltae` 0.3.2 | 149 µs | 138 µs | 1.08 |
| [`langid`](../pkgs/langid) `parse` | Parse and maximise 1,000 tags | `unic-langid` 0.9.6 | 85.6 µs | 87.3 µs | 0.98 |
| [`linebreak`](../pkgs/linebreak) `find` | 64 KiB of English text | `icu_segmenter` 2.4.0 | 581 µs | 321 µs | 1.81 |
| [`linkify`](../pkgs/linkify) `links` | 70 KiB of text with 300 links | `linkify` 0.12.0 | 23.2 µs | 17.7 µs | 1.31 |
| [`litemap`](../pkgs/litemap) `build` | Collect 5,000 pairs in any order | `litemap` 0.8.3 | 66.2 µs | 84.6 µs | 0.78 |
| [`litemap`](../pkgs/litemap) `get` | Look up 5,000 keys in a map of 5,000 | `litemap` 0.8.3 | 109 µs | 143 µs | 0.76 |
| [`litemap`](../pkgs/litemap) `insert` | Insert 1,000 pairs one by one | `litemap` 0.8.3 | 45.2 µs | 95.2 µs | 0.48 |
| [`lzw`](../pkgs/lzw) `decode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 157 µs | 78.8 µs | 1.99 |
| [`lzw`](../pkgs/lzw) `encode` | 256 x 256 pixels in 16 colours, GIF order | `weezl` 0.1.12 | 803 µs | 442 µs | 1.82 |
| [`mail`](../pkgs/mail) `parse` | Text and an attachment, 100 KiB | `mailparse` 0.19.0 | 114 µs | 101 µs | 1.13 |
| [`mail_word`](../pkgs/mail_word) `encode` | 500 subjects in many scripts | `email-encoding` 0.4.4 | 73.4 µs | 60.6 µs | 1.21 |
| [`maxminddb`](../pkgs/maxminddb) `lookup` | 1,000 addresses, 200 networks | `maxminddb` 0.34.1 | 55.8 µs | 56.7 µs | 0.99 |
| [`min_max_heap`](../pkgs/min_max_heap) `build` | Heap order for 10,000 numbers | `min-max-heap` 1.3.0 | 45.4 µs | 41.8 µs | 1.09 |
| [`min_max_heap`](../pkgs/min_max_heap) `push_pop` | Push 5,000 and pop from both ends | `min-max-heap` 1.3.0 | 310 µs | 181 µs | 1.72 |
| [`multibase`](../pkgs/multibase) `base32` | Encode 64 KiB | `multibase` 0.9.3 | 29.3 µs | 19.0 µs | 1.54 |
| [`multibase`](../pkgs/multibase) `base32_decode` | Decode 102 KiB of text | `multibase` 0.9.3 | 31.2 µs | 14.8 µs | 2.11 |
| [`multibase`](../pkgs/multibase) `base62` | 1,000 numbers | `base62` 2.3.0 | 21.7 µs | 9.45 µs | 2.30 |
| [`multibase`](../pkgs/multibase) `varint` | Write and read 10,000 numbers | `unsigned-varint` 0.8.0 | 83.3 µs | 58.2 µs | 1.43 |
| [`multipart`](../pkgs/multipart) `parse` | 10 files, 64 KiB in all | `multer` 3.1.0 | 11.5 µs | 7.35 µs | 1.57 |
| [`murmur3`](../pkgs/murmur3) `128` | 64 KiB | `murmur3` 0.6.1 | 9.63 µs | 9.91 µs | 0.97 |
| [`murmur3`](../pkgs/murmur3) `32` | 64 KiB | `murmur3` 0.6.1 | 21.2 µs | 21.7 µs | 0.98 |
| [`nanoid`](../pkgs/nanoid) `generate` | 1,000 identifiers of 21 letters | `nanoid` 0.5.0 | 36.0 µs | 17.0 µs | 2.12 |
| [`natord`](../pkgs/natord) `sort` | Sort 1,000 file names | `natord` 1.0.9 | 358 µs | 200 µs | 1.79 |
| [`ndarray`](../pkgs/ndarray) `dot` | Multiply 64 x 64 matrices | `ndarray` 0.17.2 | 11.4 µs | 11.4 µs | 1.00 |
| [`ndarray`](../pkgs/ndarray) `fold_axis` | Sum the columns of a 256 x 256 array | `ndarray` 0.17.2 | 8.40 µs | 6.75 µs | 1.24 |
| [`nested_query`](../pkgs/nested_query) `parse` | 200 queries | `serde_qs` 1.1.3 | 296 µs | 214 µs | 1.38 |
| [`normalization`](../pkgs/normalization) `nfc` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 588 µs | 306 µs | 1.92 |
| [`normalization`](../pkgs/normalization) `nfd` | 64 KiB of text in many scripts | `unicode-normalization` 0.1.26 | 444 µs | 297 µs | 1.49 |
| [`normalization`](../pkgs/normalization) `nfkc_ascii` | 64 KiB of ASCII text | `unicode-normalization` 0.1.26 | 589 µs | 102 µs | 5.77 |
| [`num_format`](../pkgs/num_format) `integer` | 2,000 numbers | `num-format` 0.4.4 | 71.0 µs | 68.3 µs | 1.04 |
| [`ogg`](../pkgs/ogg) `read` | 200 packets, 120 KiB | `ogg` 0.9.2 | 259 µs | 80.1 µs | 3.24 |
| [`ogg`](../pkgs/ogg) `write` | 200 packets, 120 KiB | `ogg` 0.9.2 | 259 µs | 79.0 µs | 3.28 |
| [`ordered_multimap`](../pkgs/ordered_multimap) `build` | Append 5,000 values under 1,000 keys | `ordered-multimap` 0.7.3 | 156 µs | 56.9 µs | 2.74 |
| [`ordered_multimap`](../pkgs/ordered_multimap) `read` | All values of 1,000 keys, then of the whole map | `ordered-multimap` 0.7.3 | 44.2 µs | 34.2 µs | 1.29 |
| [`ordered_multimap`](../pkgs/ordered_multimap) `remove` | Build, then remove 500 keys | `ordered-multimap` 0.7.3 | 194 µs | 89.3 µs | 2.17 |
| [`otp`](../pkgs/otp) `totp` | 500 codes with SHA-1 | `totp-rs` 6.0.0 | 103 µs | 82.5 µs | 1.25 |
| [`permutation`](../pkgs/permutation) `apply` | Move 5,000 numbers to an order and back | `permutation` 0.4.1 | 31.4 µs | 23.3 µs | 1.34 |
| [`permutation`](../pkgs/permutation) `sort` | The order that sorts 5,000 numbers | `permutation` 0.4.1 | 52.5 µs | 42.2 µs | 1.24 |
| [`plist`](../pkgs/plist) `parse_binary` | 300 records | `plist` 1.11.0 | 498 µs | 400 µs | 1.25 |
| [`plist`](../pkgs/plist) `parse_xml` | 300 records | `plist` 1.11.0 | 1.10 ms | 1.24 ms | 0.88 |
| [`plist`](../pkgs/plist) `write_binary` | 300 records | `plist` 1.11.0 | 307 µs | 245 µs | 1.26 |
| [`pretty`](../pkgs/pretty) `render` | Nested calls, 100 columns | `pretty` 0.12.5 | 2.64 ms | 2.96 ms | 0.89 |
| [`pretty_hex`](../pkgs/pretty_hex) `dump` | 16 KiB | `pretty-hex` 0.5.2 | 381 µs | 218 µs | 1.75 |
| [`primes`](../pkgs/primes) `is_prime` | 1,000 odd numbers of 56 bits | `primal-check` 0.3.4 | 528 µs | 152 µs | 3.47 |
| [`priority_queue`](../pkgs/priority_queue) `push_pop` | Push 5,000 items, raise each, pop them all | `priority-queue` 2.7.0 | 792 µs | 720 µs | 1.10 |
| [`public_suffix`](../pkgs/public_suffix) `domain` | 1,000 names | `publicsuffix` 2.3.0 | 51.3 µs | 39.6 µs | 1.30 |
| [`public_suffix`](../pkgs/public_suffix) `parse` | 1,700 rules | `publicsuffix` 2.3.0 | 496 µs | 245 µs | 2.02 |
| [`quoted_printable`](../pkgs/quoted_printable) `decode` | 64 KiB of UTF-8 text, encoded | `quoted_printable` 0.5.2 | 325 µs | 199 µs | 1.64 |
| [`quoted_printable`](../pkgs/quoted_printable) `encode` | 64 KiB of UTF-8 text | `quoted_printable` 0.5.2 | 306 µs | 243 µs | 1.26 |
| [`rangemap`](../pkgs/rangemap) `insert` | Insert 2,000 ranges, look up 2,000 keys | `rangemap` 1.10.0 | 602 µs | 570 µs | 1.06 |
| [`resolv_conf`](../pkgs/resolv_conf) `parse` | One file of 12 lines | `resolv-conf` 0.7.6 | 756 ns | 559 ns | 1.35 |
| [`ripemd`](../pkgs/ripemd) `hash` | RIPEMD-160 of 64 KiB | `ripemd` 0.2.0 | 204 µs | 154 µs | 1.32 |
| [`rlp`](../pkgs/rlp) `decode` | 500 lists of 9 values | `rlp` 0.6.1 | 252 µs | 190 µs | 1.33 |
| [`rlp`](../pkgs/rlp) `encode` | 500 lists of 9 values | `rlp` 0.6.1 | 77.0 µs | 40.4 µs | 1.91 |
| [`rng`](../pkgs/rng) `pcg64` | 10,000 numbers | `rand_pcg` 0.10.3 | 13.9 µs | 13.6 µs | 1.02 |
| [`rng`](../pkgs/rng) `xoshiro256` | 10,000 numbers | `rand_xoshiro` 0.8.2 | 10.4 µs | 10.4 µs | 0.99 |
| [`robust`](../pkgs/robust) `orient2d` | 10,000 triangles, half of them almost flat | `robust` 1.2.0 | 108 µs | 56.2 µs | 1.92 |
| [`roff`](../pkgs/roff) `render` | 2,000 pieces of text | `roff` 1.1.1 | 244 µs | 53.5 µs | 4.57 |
| [`ron`](../pkgs/ron) `parse` | 300 records | `ron` 0.12.3 | 998 µs | 288 µs | 3.46 |
| [`ron`](../pkgs/ron) `print` | 300 records | `ron` 0.12.3 | 439 µs | 219 µs | 2.01 |
| [`rope`](../pkgs/rope) `edit` | 1,000 insertions and removals in 64 KiB | `ropey` 1.6.1 | 164 µs | 126 µs | 1.31 |
| [`rope`](../pkgs/rope) `lines` | Read 500 lines and their positions in 64 KiB | `ropey` 1.6.1 | 170 µs | 163 µs | 1.04 |
| [`rtree`](../pkgs/rtree) `bulk` | Build a tree of 5,000 points | `rstar` 0.14.0 | 504 µs | 412 µs | 1.22 |
| [`rtree`](../pkgs/rtree) `insert` | Insert 1,000 points one by one | `rstar` 0.14.0 | 490 µs | 212 µs | 2.31 |
| [`rtree`](../pkgs/rtree) `search` | 200 rectangles and 200 nearest points among 5,000 | `rstar` 0.14.0 | 226 µs | 168 µs | 1.35 |
| [`salsa20`](../pkgs/salsa20) `secretbox` | XSalsa20-Poly1305 of 64 KiB | `crypto_secretbox` 0.1.1 | 99.3 µs | 41.7 µs | 2.38 |
| [`salsa20`](../pkgs/salsa20) `stream` | 64 KiB | `salsa20` 0.11.0 | 85.9 µs | 30.1 µs | 2.86 |
| [`scale`](../pkgs/scale) `read` | 1,000 records | `parity-scale-codec` 3.8.0 | 132 µs | 109 µs | 1.21 |
| [`scale`](../pkgs/scale) `write` | 1,000 records | `parity-scale-codec` 3.8.0 | 50.0 µs | 28.2 µs | 1.77 |
| [`seahash`](../pkgs/seahash) `hash` | 64 KiB | `seahash` 4.1.0 | 11.4 µs | 11.4 µs | 1.00 |
| [`security`](../pkgs/security) `level` | 500 names | `unicode-security` 0.1.3 | 91.4 µs | 70.0 µs | 1.31 |
| [`security`](../pkgs/security) `skeleton` | 32 KiB in many scripts | `unicode-security` 0.1.3 | 727 µs | 483 µs | 1.50 |
| [`segmentation`](../pkgs/segmentation) `sentences` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 455 µs | 308 µs | 1.48 |
| [`segmentation`](../pkgs/segmentation) `words` | 64 KiB of text in many scripts | `unicode-segmentation` 1.14.0 | 521 µs | 320 µs | 1.63 |
| [`segmentation`](../pkgs/segmentation) `words_ascii` | 64 KiB of ASCII text | `unicode-segmentation` 1.14.0 | 238 µs | 246 µs | 0.97 |
| [`selectors`](../pkgs/selectors) `select` | Four selectors on a page of 40 KiB | `scraper` 0.27.0 | 70.4 µs | 69.1 µs | 1.02 |
| [`shellexpand`](../pkgs/shellexpand) `expand` | 500 paths | `shellexpand` 3.1.2 | 55.2 µs | 47.0 µs | 1.18 |
| [`shlex`](../pkgs/shlex) `join` | Quote and join 1,000 words | `shlex` 1.3.0 | 72.8 µs | 32.0 µs | 2.28 |
| [`shlex`](../pkgs/shlex) `split` | Split 1,000 quoted words | `shlex` 1.3.0 | 98.5 µs | 49.8 µs | 1.98 |
| [`slug`](../pkgs/slug) `slugify` | Titles in many scripts, 32 KiB in all | `slug` 0.1.6 | 102 µs | 115 µs | 0.89 |
| [`smallvec`](../pkgs/smallvec) `push` | Fill 2,000 lists of 4 numbers without the heap | `smallvec` 1.16.7 | 10.2 µs | 12.6 µs | 0.81 |
| [`smallvec`](../pkgs/smallvec) `spill` | Fill 1,000 lists of 8 numbers, 4 of them without the heap | `smallvec` 1.16.7 | 20.9 µs | 29.8 µs | 0.70 |
| [`smawk`](../pkgs/smawk) `online` | Online column minima of 2,000 columns | `smawk` 0.3.3 | 59.0 µs | 61.1 µs | 0.97 |
| [`sourcemap`](../pkgs/sourcemap) `lookup` | 1,000 places among 3,000 mappings | `sourcemap` 9.3.2 | 42.6 µs | 27.8 µs | 1.53 |
| [`sourcemap`](../pkgs/sourcemap) `parse` | 3,000 mappings | `sourcemap` 9.3.2 | 122 µs | 50.2 µs | 2.43 |
| [`spdx`](../pkgs/spdx) `allows` | Parse and decide 500 expressions | `spdx` 0.13.8 | 160 µs | 115 µs | 1.40 |
| [`stats`](../pkgs/stats) `gamma_p` | 1,000 values | `statrs` 0.19.1 | 83.8 µs | 69.3 µs | 1.21 |
| [`stats`](../pkgs/stats) `normal_cdf` | 2,000 values | `statrs` 0.19.1 | 18.9 µs | 12.7 µs | 1.49 |
| [`stats`](../pkgs/stats) `student_quantile` | 200 values | `statrs` 0.19.1 | 120 µs | 102 µs | 1.18 |
| [`stemmer`](../pkgs/stemmer) `english` | 5,000 words | `rust-stemmers` 1.2.0 | 817 µs | 601 µs | 1.36 |
| [`stringprep`](../pkgs/stringprep) `saslprep` | 1,000 names in many scripts | `stringprep` 0.1.5 | 121 µs | 113 µs | 1.07 |
| [`strsim`](../pkgs/strsim) `damerau` | Damerau-Levenshtein, 200 pairs of names | `strsim` 0.11.1 | 363 µs | 177 µs | 2.06 |
| [`strsim`](../pkgs/strsim) `jaro_winkler` | 200 pairs of names | `strsim` 0.11.1 | 129 µs | 64.7 µs | 2.00 |
| [`strsim`](../pkgs/strsim) `levenshtein` | 200 pairs of names | `strsim` 0.11.1 | 114 µs | 66.6 µs | 1.72 |
| [`structured_fields`](../pkgs/structured_fields) `dictionary` | 500 headers | `sfv` 0.17.0 | 606 µs | 403 µs | 1.50 |
| [`terminfo`](../pkgs/terminfo) `expand` | Move the cursor 200 times, set 200 colours | `terminfo` 0.9.0 | 101 µs | 38.0 µs | 2.67 |
| [`terminfo`](../pkgs/terminfo) `parse` | One entry with 133 strings | `terminfo` 0.9.0 | 18.2 µs | 6.86 µs | 2.66 |
| [`textwrap`](../pkgs/textwrap) `first_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 724 µs | 436 µs | 1.66 |
| [`textwrap`](../pkgs/textwrap) `optimal_fit` | 64 KiB of English to 72 columns | `textwrap` 0.16.4 | 2.11 ms | 1.21 ms | 1.74 |
| [`tiff`](../pkgs/tiff) `read` | 200 x 200 pixels in RGB, LZW | `tiff` 0.11.3 | 621 µs | 446 µs | 1.39 |
| [`tinytemplate`](../pkgs/tinytemplate) `render` | A table of 200 rows | `tinytemplate` 1.2.1 | 62.8 µs | 56.9 µs | 1.10 |
| [`tree`](../pkgs/tree) `show` | 1,000 nodes | `termtree` 1.0.0 | 34.4 µs | 20.3 µs | 1.70 |
| [`truncate`](../pkgs/truncate) `end` | 1,000 names to 12 columns | `unicode-truncate` 2.0.1 | 64.2 µs | 58.5 µs | 1.10 |
| [`ttf`](../pkgs/ttf) `outline` | Outlines of 200 characters | `ttf-parser` 0.25.1 | 72.3 µs | 71.3 µs | 1.01 |
| [`twofish`](../pkgs/twofish) `cbc` | Twofish-256-CBC of 64 KiB | `twofish` 0.8.0 | 23.8 ms | 366 µs | 65.19 |
| [`ucd`](../pkgs/ucd) `identifiers` | Which characters of 64 KiB can start or continue a name | `unicode-ident` 1.0.27 | 117 µs | 179 µs | 0.65 |
| [`ucd`](../pkgs/ucd) `script` | The script of each character in 64 KiB | `unicode-script` 0.5.9 | 756 µs | 169 µs | 4.49 |
| [`ulid`](../pkgs/ulid) `format` | 1,000 identifiers | `ulid` 3.0.0 | 29.2 µs | 22.3 µs | 1.31 |
| [`ulid`](../pkgs/ulid) `parse` | 1,000 identifiers | `ulid` 3.0.0 | 9.65 µs | 8.78 µs | 1.10 |
| [`unescaper`](../pkgs/unescaper) `unescape` | 64 KiB with an escape in most sentences | `unescaper` 0.2.0 | 269 µs | 42.3 µs | 6.36 |
| [`union_find`](../pkgs/union_find) `union` | 10,000 unions of 10,000 keys, then find each | `ena` 0.14.4 | 264 µs | 231 µs | 1.14 |
| [`unit_prefix`](../pkgs/unit_prefix) `decimal` | 10,000 numbers | `unit-prefix` 0.5.2 | 62.0 µs | 66.4 µs | 0.93 |
| [`version`](../pkgs/version) `compare` | 1,000 pairs | `version-compare` 0.2.2 | 105 µs | 23.6 µs | 4.43 |
| [`wildmatch`](../pkgs/wildmatch) `matches` | Two patterns against 1,000 names | `wildmatch` 2.7.0 | 90.4 µs | 84.3 µs | 1.07 |
| [`winnow`](../pkgs/winnow) `sum` | Evaluate 16 KiB of nested sums | `winnow` 1.0.5 | 59.8 µs | 61.2 µs | 0.98 |
| [`y4m`](../pkgs/y4m) `copy` | Read and write 20 frames of 160 x 120 | `y4m` 0.8.0 | 51.5 µs | 40.2 µs | 1.28 |
| [`z85`](../pkgs/z85) `decode` | 80 KiB of text | `z85` 3.0.7 | 47.5 µs | 37.3 µs | 1.27 |
| [`z85`](../pkgs/z85) `encode` | 64 KiB | `z85` 3.0.7 | 63.8 µs | 65.7 µs | 0.97 |
| [`zerotrie`](../pkgs/zerotrie) `build` | Build a trie of 4,000 paths | `zerotrie` 0.2.5 | 2.62 ms | 1.20 ms | 2.18 |
| [`zerotrie`](../pkgs/zerotrie) `get` | Look up 4,000 paths | `zerotrie` 0.2.5 | 530 µs | 461 µs | 1.15 |
| [`zopfli`](../pkgs/zopfli) `deflate` | 8 KiB of text, 5 iterations | `zopfli` 0.8.4 | 15.5 ms | 15.6 ms | 0.99 |
<!-- /results -->

## What made ports slow, and what fixed them

In the first measurement, 68 scenes took more than twice as long as the crate, and the median ratio was 0.78. Now it is 8 scenes, 7 of them AES, and the median is 1.31. The instructions each function executes were counted with Valgrind, and the code was read. Most of the slow ones had one of these causes. The numbers are the ratios before and after the change, so they can differ a little from the table above, which was measured later.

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
- **`smallvec`, `langid`.** No single place stands out. These are short operations, where a check of the bounds or a value read back from memory already shows.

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
