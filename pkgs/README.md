# Packages

Every folder here is a package of its own. Its README says how to add it to a project, how to use it, and how it differs from the original. [The README of the repository](../README.md) groups the packages by field.

This page shows how fast they are next to the Rust crates they come from.

- [Ports of Rust crates](#ports-of-rust-crates)
  - [Slower than the crate](#slower-than-the-crate)
  - [All ports](#all-ports)
- [Other packages compared with Rust](#other-packages-compared-with-rust)
- [Packages not compared with Rust](#packages-not-compared-with-rust)

## Ports of Rust crates

The speed of the crate is 1: **above 1 the port is faster, below 1 it is slower**. The port and the crate got the same input, and gave the same output. The speed of a package is the median of its scenes. The crates named here are those that were measured; some packages cover more, which [the list by rank](../CRATES.md#ported-crates) shows. [How it was measured](../bench/CRATES.md), with the times, the machine and [why some are slower](../bench/CRATES.md#why-some-are-still-slower).

<!-- results -->
254 scenes from 154 packages. The port is more than 1.1 times as fast in 163, about the same in 60, and slower in 31, of which 2 are more than 5 times slower. The median ratio is 1.25.

### Slower than the crate

The scenes in which the port takes more than 1.1 times as long, the slowest first.

| Package and scene | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| [`aes`](aes#speed) `ctr` | AES-128-CTR of 64 KiB | `aes` 0.9.4 | 0.18 |
| [`gcm_siv`](gcm_siv#speed) `seal` | AES-256-GCM-SIV of 64 KiB | `aes-gcm-siv` 0.12.1 | 0.19 |
| [`cipher`](cipher#speed) `cbc_encrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 0.21 |
| [`cipher`](cipher#speed) `cmac` | AES-128-CMAC of 64 KiB | `cmac` 0.8.0 | 0.22 |
| [`cipher`](cipher#speed) `cbc_decrypt` | AES-256-CBC of 64 KiB | `cbc` 0.2.1 | 0.27 |
| [`cipher`](cipher#speed) `key_wrap` | Wrap 200 keys of 32 bytes | `aes-kw` 0.3.1 | 0.27 |
| [`cipher`](cipher#speed) `ccm` | AES-128-CCM of 64 KiB | `ccm` 0.6.1 | 0.29 |
| [`grid`](grid#speed) `turn` | Turn a grid of 100 by 80 and flip it | `grid` 0.18.0 | 0.51 |
| [`litemap`](litemap#speed) `insert` | Insert 1,000 pairs one by one | `litemap` 0.8.3 | 0.52 |
| [`json_schema`](json_schema#speed) `accepts` | 300 records | `jsonschema` 0.46.10 | 0.58 |
| [`ucd`](ucd#speed) `identifiers` | Which characters of 64 KiB can start or continue a name | `unicode-ident` 1.0.27 | 0.61 |
| [`litemap`](litemap#speed) `get` | Look up 5,000 keys in a map of 5,000 | `litemap` 0.8.3 | 0.66 |
| [`smallvec`](smallvec#speed) `spill` | Fill 1,000 lists of 8 numbers, 4 of them without the heap | `smallvec` 1.16.7 | 0.68 |
| [`arraydeque`](arraydeque#speed) `queue` | 10,000 pushes and pops at both ends | `arraydeque` 0.5.1 | 0.71 |
| [`pretty`](pretty#speed) `render` | Nested calls, 100 columns | `pretty` 0.12.5 | 0.72 |
| [`bincode`](bincode#speed) `write` | 1,000 records in the standard format of version 2 | `bincode` 2.0.1 | 0.74 |
| [`interval_tree`](interval_tree#speed) `query` | 2,000 queries of 5,000 intervals | `sif-itree` 0.4.1 | 0.75 |
| [`segment_tree`](segment_tree#speed) `lazy` | 2,000 changes and queries of ranges of 4,096 numbers | `ac-library-rs` 0.2.0 | 0.78 |
| [`aho_corasick`](aho_corasick#speed) `chars` | Find 500 words in 100 KB of Japanese | `daachorse` 5.1.0 | 0.79 |
| [`fuse_filter`](fuse_filter#speed) `build` | Build a filter of 50,000 numbers | `xorf` 0.13.0 | 0.80 |
| [`plist`](plist#speed) `parse_binary` | 300 records | `plist` 1.11.0 | 0.83 |
| [`segment_tree`](segment_tree#speed) `fenwick` | Add to 5,000 of 4,096 numbers, sum a prefix each time | `ac-library-rs` 0.2.0 | 0.83 |
| [`aho_corasick`](aho_corasick#speed) `find` | Find 500 words in 100 KB of English | `daachorse` 5.1.0 | 0.84 |
| [`interval_tree`](interval_tree#speed) `build` | Build a tree of 5,000 intervals | `sif-itree` 0.4.1 | 0.86 |
| [`fst`](fst#speed) `get` | Look up 4,000 paths | `fst` 0.4.7 | 0.87 |
| [`slug`](slug#speed) `slugify` | Titles in many scripts, 32 KiB in all | `slug` 0.1.6 | 0.87 |
| [`langid`](langid#speed) `parse` | Parse and maximise 1,000 tags | `unic-langid` 0.9.6 | 0.88 |
| [`distr`](distr#speed) `gamma` | 10,000 numbers | `rand_distr` 0.6.0 | 0.89 |
| [`smawk`](smawk#speed) `online` | Online column minima of 2,000 columns | `smawk` 0.3.3 | 0.89 |
| [`ego_tree`](ego_tree#speed) `build` | Append 5,000 nodes to parents all over the tree | `ego-tree` 0.11.1 | 0.90 |
| [`zerotrie`](zerotrie#speed) `get` | Look up 4,000 paths | `zerotrie` 0.2.5 | 0.90 |

### All ports

| Package | Crate | Speed | Each scene | What it does |
| --- | --- | ---: | --- | --- |
| [`aes`](aes#speed) | `aes` 0.9.4 | 0.18 | `ctr` 0.18 | The AES-128, 192 and 256 block ciphers |
| [`aho_corasick`](aho_corasick#speed) | `daachorse` 5.1.0 | 0.98 | `build` 1.11, `chars` 0.79, `find` 0.84, `rare` 1.26 | Finds many words in a text in one pass |
| [`approx`](approx#speed) | `approx` 0.5.1 | 1.22 | `near` 1.22 | Whether two floating point numbers are about equal |
| [`arraydeque`](arraydeque#speed) | `arraydeque` 0.5.1 | 0.71 | `queue` 0.71 | A queue with a fixed capacity and two ends |
| [`atlas`](atlas#speed) | `etagere` 0.3.1 | 1.13 | `allocate` 1.13 | Allocates small rectangles inside a large area, in shelves |
| [`bech32`](bech32#speed) | `bech32` 0.12.0 | 1.96 | `decode` 1.83, `encode` 2.09 | Bech32, Bech32m and segwit addresses |
| [`bidi`](bidi#speed) | `unicode-bidi` 0.3.18 | 1.66 | `levels` 1.66 | Reorders lines that mix in text written from right to left |
| [`bimap`](bimap#speed) | `bimap` 0.6.3 | 7.98 | `insert` 7.98 | A one-to-one table that can be looked up by the value on either side |
| [`bincode`](bincode#speed) | `postcard` 1.2.0, `bincode` 2.0.1 | 1.04 | `postcard` 1.04, `read` 1.29, `write` 0.74 | The binary data that Rust programs write with serde |
| [`bip39`](bip39#speed) | `bip39` 3.0.0 | 1.63 | `encode` 2.09, `seed` 1.18 | Turns random numbers into a list of English words |
| [`bit_packing`](bit_packing#speed) | `bitpacking` 0.9.3 | 1.04 | `pack` 1.14, `unpack` 0.94 | Lists of small or rising numbers in as few bits as they need |
| [`bit_vec`](bit_vec#speed) | `bit-vec` 0.8.0 | 1.30 | `logic` 1.62, `push` 1.30, `read` 1.00 | A growing list of bits, with logic on whole lists |
| [`blowfish`](blowfish#speed) | `bcrypt` 0.19.3, `blowfish` 0.10.0 | 0.99 | `bcrypt` 0.97, `cbc` 1.01 | Blowfish. Password hashes |
| [`bm25`](bm25#speed) | `bm25` 2.3.2 | 2.90 | `search` 2.90 | Ranks documents by how well they match the words of a query (Okapi BM25) |
| [`borsh`](borsh#speed) | `borsh` 1.9.0 | 1.45 | `read` 1.96, `write` 0.94 | The Borsh of NEAR and Solana |
| [`bs58`](bs58#speed) | `bs58` 0.5.1 | 1.88 | `decode` 2.30, `encode` 1.46 | Base58, and Base58Check with its checksum |
| [`bson`](bson#speed) | `bson` 3.1.0 | 1.81 | `decode` 2.48, `encode` 1.13 | The documents of MongoDB |
| [`bzip2`](bzip2#speed) | `bzip2` 0.6.1 | 1.17 | `compress` 1.09, `decompress` 1.25 | Compresses and decompresses bzip2 |
| [`caseless`](caseless#speed) | `caseless` 0.2.2 | 1.12 | `compatibility` 1.03, `fold` 1.22 | Compares while ignoring case, as Unicode defines it |
| [`cassowary`](cassowary#speed) | `cassowary` 0.3.0 | 2.12 | `layout` 2.12 | Solves linear constraints of different strengths |
| [`cesu8`](cesu8#speed) | `cesu8` 1.1.0 | 2.87 | `decode` 4.52, `encode` 1.22 | CESU-8, and the modified UTF-8 that Java class files and JNI use |
| [`cfb`](cfb#speed) | `cfb` 0.17.0 | 1.63 | `read` 1.63 | Reads and writes compound files (the container of DOC, XLS, MSG and MSI) |
| [`cipher`](cipher#speed) | `cbc` 0.2.1, `ccm` 0.6.1, `cmac` 0.8.0, `aes-kw` 0.3.1 | 0.27 | `cbc_decrypt` 0.27, `cbc_encrypt` 0.21, `ccm` 0.29, `cmac` 0.22, `key_wrap` 0.27 | Modes for block ciphers. CCM, which also authenticates. Authentication codes made with a block cipher. Wraps one key with another (RFC 3394 and 5649) |
| [`cityhash`](cityhash#speed) | `cityhash-rs` 1.0.1 | 0.98 | `128` 0.98 | The 128-bit version of CityHash |
| [`cobs`](cobs#speed) | `cobs` 0.5.1 | 3.22 | `decode` 1.58, `encode` 4.86 | Turns bytes into bytes without zeros |
| [`color_quant`](color_quant#speed) | `color_quant` 1.1.0 | 1.12 | `learn` 1.12 | Reduces the colours of an image to 256 or fewer (NeuQuant) |
| [`complex`](complex#speed) | `num-complex` 0.4.6 | 0.96 | `arithmetic` 1.01, `exp` 0.92 | Complex numbers |
| [`crc`](crc#speed) | `crc` 3.4.0 | 4.04 | `16` 4.08, `32` 4.00 | CRCs from 3 to 64 bits wide |
| [`css`](css#speed) | `cssparser` 0.37.0 | 1.25 | `parse` 1.06, `tokenize` 1.45 | The tokens of CSS, its rules and declarations, and `2n+1` |
| [`cvss`](cvss#speed) | `cvss` 3.0.0 | 2.53 | `score` 2.53 | Reads the notation of CVSS 2.0, 3.0, 3.1 and 4.0, the severity of vulnerabilities, and computes the score |
| [`data_url`](data_url#speed) | `data-url` 0.3.2 | 13.43 | `parse` 13.43 | Reads `data:` URLs by the same rules as browsers (WHATWG) |
| [`ddsketch`](ddsketch#speed) | `sketches-ddsketch` 0.4.2 | 1.02 | `add` 1.02 | Estimates quantiles in little memory |
| [`demangle`](demangle#speed) | `rustc-demangle` 0.1.28 | 1.33 | `demangle` 1.33 | Turns Rust symbol names back into readable form |
| [`des`](des#speed) | `des` 0.9.0 | 1.59 | `triple_cbc` 1.59 | DES and 3DES |
| [`deunicode`](deunicode#speed) | `deunicode` 1.6.2 | 1.25 | `ascii` 1.25 | Turns any character into ASCII that reads much the same |
| [`diagnostic`](diagnostic#speed) | `annotate-snippets` 0.12.18 | 1.01 | `render` 1.01 | Error reports that point at places in the source text |
| [`distr`](distr#speed) | `rand_distr` 0.6.0 | 1.13 | `gamma` 0.89, `normal` 1.36 | Normal, gamma, Poisson and other distributions, and weighted choice |
| [`double_array`](double_array#speed) | `yada` 0.7.0 | 1.27 | `build` 10.76, `get` 0.99, `prefixes` 1.27 | Finds every key at the start of a text, for the dictionaries of tokenisers |
| [`ego_tree`](ego_tree#speed) | `ego-tree` 0.11.1 | 0.91 | `build` 0.90, `move` 0.91, `walk` 1.06 | A tree whose nodes are named by number, and moved in constant time |
| [`email`](email#speed) | `email_address` 0.2.10 | 3.24 | `parse` 3.24 | Validates email addresses and splits them into parts |
| [`encoding`](encoding#speed) | `encoding_rs` 0.8.44 | 1.55 | `latin_decode` 1.55, `sjis_decode` 1.10, `sjis_encode` 2.01 | Reads and writes the 39 character encodings of the WHATWG standard |
| [`fax`](fax#speed) | `fax` 0.2.7 | 2.68 | `decode` 3.30, `encode` 2.06 | Reads and writes the black and white images of fax machines (CCITT Group 3 and Group 4) |
| [`fst`](fst#speed) | `fst` 0.4.7 | 1.19 | `build` 2.55, `fuzzy` 1.00, `get` 0.87, `stream` 1.19, `union` 1.24 | Sorted sets and maps in a few bytes, searched by range, by prefix and for near matches |
| [`fuse_filter`](fuse_filter#speed) | `xorf` 0.13.0 | 0.88 | `build` 0.80, `contains` 0.95 | A set that is smaller and quicker than a Bloom filter, and is wrong as seldom |
| [`gcm_siv`](gcm_siv#speed) | `aes-gcm-siv` 0.12.1 | 0.19 | `seal` 0.19 | Authenticated encryption that holds up better when a nonce is reused (RFC 8452) |
| [`graphql`](graphql#speed) | `graphql-parser` 0.4.1 | 1.67 | `parse` 2.38, `print` 0.95 | Reads and writes GraphQL queries and schemas |
| [`grid`](grid#speed) | `grid` 0.18.0 | 1.22 | `insert` 1.94, `turn` 0.51 | A two-dimensional grid that grows by rows and columns, and turns |
| [`half`](half#speed) | `half` 2.7.1 | 1.00 | `from_f32` 1.00, `to_f32` 1.00 | 16-bit floating point numbers (IEEE 754 binary16 and bfloat16) |
| [`handlebars`](handlebars#speed) | `handlebars` 6.4.4 | 2.74 | `render` 2.74 | Handlebars templates |
| [`hashbag`](hashbag#speed) | `hashbag` 0.1.13 | 1.82 | `count` 1.67, `difference` 1.98 | A set that counts how often each item is in it |
| [`hdr`](hdr#speed) | `hdrhistogram` 7.6.0 | 1.20 | `encode` 0.94, `record` 1.45 | A histogram that counts values over a wide range with a fixed number of significant digits |
| [`heck`](heck#speed) | `heck` 0.5.0 | 3.20 | `camel` 3.21, `snake` 3.20 | Changes the case style of names |
| [`html_parser`](html_parser#speed) | `html5ever` 0.39.0 | 1.84 | `parse` 1.84 | Parses HTML into a tree by the same rules as browsers, and writes it back out |
| [`http_auth`](http_auth#speed) | `http-auth` 0.1.10 | 1.45 | `parse` 1.45 | Reads `WWW-Authenticate` and makes the answers for Basic and Digest (MD5, SHA-256, `-sess`, `auth-int`, `userhash`) |
| [`http_range`](http_range#speed) | `http-range-header` 0.4.2 | 0.98 | `parse` 0.98 | Reads the `Range` header and turns it into ranges for the size of the file |
| [`humantime`](humantime#speed) | `humantime` 2.4.0 | 1.13 | `format` 1.17, `parse` 1.10 | Reads and writes durations such as `1h 30m` |
| [`inflector`](inflector#speed) | `Inflector` 0.11.4 | 2.47 | `plural` 2.62, `table_case` 2.31 | English plurals, singulars and ordinals, and the names of tables, classes and foreign keys |
| [`ini`](ini#speed) | `rust-ini` 0.21.3 | 2.18 | `parse` 2.18 | INI files |
| [`interner`](interner#speed) | `string-interner` 0.20.0 | 1.02 | `intern` 1.02 | Gives equal strings the same small number |
| [`interval_tree`](interval_tree#speed) | `sif-itree` 0.4.1 | 0.81 | `build` 0.86, `query` 0.75 | Finds which of many intervals overlap a point or a range |
| [`iri`](iri#speed) | `iri-string` 0.7.16 | 0.94 | `parse` 0.94 | Reads the URIs of RFC 3986 and the IRIs of RFC 3987, resolves relative references and normalizes |
| [`iso8601`](iso8601#speed) | `ixdtf` 0.6.7 | 1.12 | `parse` 1.12 | Reads date-times with the annotations of RFC 9557 (time zone, calendar). Reads ISO 8601 dates (calendar, week and ordinal), times and durations |
| [`itertools`](itertools#speed) | `itertools` 0.14.0 | 1.70 | `combinations` 4.04, `kmerge` 0.99, `unique` 1.70 | Adjacent items, combinations, permutations and handling of duplicates |
| [`js_number`](js_number#speed) | `ryu-js` 1.0.4 | 1.54 | `format` 1.54 | Writes numbers the way JavaScript does |
| [`json5`](json5#speed) | `json5` 1.3.8 | 1.89 | `parse` 1.19, `print` 2.60 | JSON for writing by hand |
| [`json_canonical`](json_canonical#speed) | `serde_json_canonicalizer` 0.4.1 | 4.48 | `print` 4.48 | The canonical form of RFC 8785 |
| [`json_comments`](json_comments#speed) | `json-strip-comments` 3.1.3 | 2.04 | `strip` 2.04 | Blanks out comments and trailing commas in the JSON of configuration files |
| [`json_patch`](json_patch#speed) | `json-patch` 4.2.0 | 1.21 | `apply` 1.22, `merge` 1.19 | Makes and applies JSON patches (RFC 6902, and Merge Patch, RFC 7396). Points at places inside JSON in the form `/a/0/b` (RFC 6901) |
| [`json_schema`](json_schema#speed) | `jsonschema` 0.46.10 | 0.58 | `accepts` 0.58 | Checks a JSON value against the rules of a JSON Schema (draft 2020-12) and returns where rules are broken |
| [`jsonpath`](jsonpath#speed) | `jsonpath-rust` 1.0.13 | 6.34 | `query` 6.34 | Picks values, or where they are, out of JSON with JSONPath (RFC 9535) |
| [`lab`](lab#speed) | `deltae` 0.3.2 | 0.98 | `ciede2000` 0.98 | How different two colours look (CIEDE2000, CIE94, CMC and CIE76), and conversion between L\*a\*b\*, LCh and XYZ |
| [`langid`](langid#speed) | `unic-langid` 0.9.6 | 0.88 | `parse` 0.88 | Reads language tags such as `zh-Hant-TW` (BCP 47), writes them in canonical form, matches them, and fills in the missing parts (CLDR 44) |
| [`linebreak`](linebreak#speed) | `icu_segmenter` 2.4.0 | 1.88 | `find` 1.88 | Where a line may be broken (UAX #14) |
| [`linked_list`](linked_list#speed) | `dlv-list` 0.6.0 | 0.91 | `move` 0.91 | A doubly linked list with handles that stay valid |
| [`linkify`](linkify#speed) | `linkify` 0.12.0 | 1.11 | `links` 1.11 | The ranges of URLs and email addresses in text |
| [`litemap`](litemap#speed) | `litemap` 0.8.3 | 0.66 | `build` 1.22, `get` 0.66, `insert` 0.52 | A map kept as one sorted `Vec` |
| [`lzw`](lzw#speed) | `weezl` 0.1.12 | 1.73 | `decode` 1.71, `encode` 1.76 | The LZW compression of GIF and TIFF |
| [`mail`](mail#speed) | `mailparse` 0.19.0 | 1.32 | `parse` 1.32 | Reads the headers, MIME tree, bodies, dates and address lists of emails |
| [`mail_word`](mail_word#speed) | `email-encoding` 0.4.4 | 1.07 | `encode` 1.07 | Puts Japanese and other non-ASCII text into email headers (RFC 2047) |
| [`maxminddb`](maxminddb#speed) | `maxminddb` 0.34.1 | 1.18 | `lookup` 1.18 | Looks up the country or organization of an IP address in `.mmdb` files such as GeoLite2 |
| [`min_max_heap`](min_max_heap#speed) | `min-max-heap` 1.3.0 | 1.33 | `build` 1.06, `push_pop` 1.60 | A priority queue that gives both the smallest and the largest |
| [`multibase`](multibase#speed) | `multibase` 0.9.3, `base62` 2.3.0, `unsigned-varint` 0.8.0 | 2.04 | `base32` 1.97, `base32_decode` 2.80, `base62` 2.12, `varint` 1.35 | Variable-length numbers, 7 bits at a time. Hashes prefixed with their kind and length. Encodings whose first character tells the base. Writes numbers briefly, with letters and digits only |
| [`multipart`](multipart#speed) | `multer` 3.1.0 | 1.67 | `parse` 1.67 | Reads multipart/form-data, which browsers use to send files |
| [`murmur3`](murmur3#speed) | `murmur3` 0.6.1 | 1.04 | `128` 1.08, `32` 1.00 | The 32-bit version of MurmurHash3 and its 128-bit version for x64 |
| [`nanoid`](nanoid#speed) | `nanoid` 0.5.0 | 1.96 | `generate` 1.96 | Short random identifiers that are safe in URLs |
| [`natord`](natord#speed) | `natord` 1.0.9 | 1.63 | `sort` 1.63 | Compares the numbers inside names by value |
| [`ndarray`](ndarray#speed) | `ndarray` 0.17.2 | 1.15 | `dot` 1.06, `fold_axis` 1.25 | Multi-dimensional arrays |
| [`nested_query`](nested_query#speed) | `serde_qs` 1.1.3 | 1.21 | `parse` 1.21 | Converts between nested query strings such as `a[b][]=1` and `std.json.Value` |
| [`normalization`](normalization#speed) | `unicode-normalization` 0.1.26 | 1.83 | `nfc` 1.83, `nfd` 1.30, `nfkc_ascii` 4.26 | NFC, NFD, NFKC and NFKD |
| [`num_format`](num_format#speed) | `num-format` 0.4.4 | 1.20 | `integer` 1.20 | Digit grouping for 542 locales |
| [`ogg`](ogg#speed) | `ogg` 0.9.2 | 2.88 | `read` 2.82, `write` 2.95 | The Ogg container |
| [`ordered_multimap`](ordered_multimap#speed) | `ordered-multimap` 0.7.3 | 1.85 | `build` 2.51, `read` 1.19, `remove` 1.85 | A map with many values for a key that keeps the order of insertion |
| [`otp`](otp#speed) | `totp-rs` 6.0.0 | 1.39 | `totp` 1.39 | The 6-digit codes of authenticator apps (HOTP and TOTP) |
| [`permutation`](permutation#speed) | `permutation` 0.4.1 | 1.53 | `apply` 0.98, `sort` 2.07 | The order that sorts a list, to apply to other lists, undo and combine |
| [`persistent`](persistent#speed) | `rpds` 1.2.1 | 5.38 | `map` 5.06, `sorted` 5.38, `vector` 11.08 | Maps and lists where every change gives a new version and the old ones stay |
| [`plist`](plist#speed) | `plist` 1.11.0 | 1.04 | `parse_binary` 0.83, `parse_xml` 1.04, `write_binary` 1.29 | Reads and writes the settings files of Apple (plist), both as XML and in binary form |
| [`pretty`](pretty#speed) | `pretty` 0.12.5 | 0.72 | `render` 0.72 | A pretty printer that chooses where to break lines to fit a width (Wadler's method) |
| [`pretty_hex`](pretty_hex#speed) | `pretty-hex` 0.5.2 | 1.55 | `dump` 1.55 | Shows bytes in hexadecimal with addresses and characters |
| [`primes`](primes#speed) | `primal-check` 0.3.4 | 16.49 | `is_prime` 16.49 | Primality tests for 64-bit integers (never wrong), factorization, and detection of perfect powers |
| [`priority_queue`](priority_queue#speed) | `priority-queue` 2.7.0 | 0.98 | `push_pop` 0.98 | A priority queue whose waiting items can be found by key, given another priority or removed |
| [`public_suffix`](public_suffix#speed) | `publicsuffix` 2.3.0 | 1.57 | `domain` 1.07, `parse` 2.06 | Where the part of a domain that anyone can register under ends |
| [`quoted_printable`](quoted_printable#speed) | `quoted_printable` 0.5.2 | 1.69 | `decode` 1.80, `encode` 1.58 | An encoding for the bodies of emails |
| [`rangemap`](rangemap#speed) | `rangemap` 1.10.0 | 1.00 | `insert` 1.00 | Maps and sets keyed by ranges |
| [`ranked_set`](ranked_set#speed) | `skiplist` 2.0.1 | 2.70 | `insert` 2.70 | A sorted set that also knows positions |
| [`resolv_conf`](resolv_conf#speed) | `resolv-conf` 0.7.6 | 1.21 | `parse` 1.21 | Reads `/etc/resolv.conf`: which name servers to ask, and how |
| [`ripemd`](ripemd#speed) | `ripemd` 0.2.0 | 1.05 | `hash` 1.05 | RIPEMD-160 |
| [`rlp`](rlp#speed) | `rlp` 0.6.1 | 1.36 | `decode` 1.17, `encode` 1.55 | The RLP of Ethereum |
| [`rng`](rng#speed) | `rand_pcg` 0.10.3, `rand_xoshiro` 0.8.2 | 0.99 | `pcg64` 1.00, `xoshiro256` 0.99 | Random numbers that give the same sequence for the same seed |
| [`robust`](robust#speed) | `robust` 1.2.0 | 1.99 | `orient2d` 1.99 | Decides the orientation of points, and whether a point is inside a circle or sphere, without being misled by rounding errors (Shewchuk's predicates) |
| [`roff`](roff#speed) | `roff` 1.1.1 | 5.04 | `render` 5.04 | Builds man pages |
| [`ron`](ron#speed) | `ron` 0.12.3 | 2.25 | `parse` 3.22, `print` 1.28 | Reads and writes RON, the notation for Rust data, as a tree of named values |
| [`rope`](rope#speed) | `ropey` 1.6.1 | 1.54 | `edit` 1.30, `lines` 1.78 | A string suited to editing long documents |
| [`rtree`](rtree#speed) | `rstar` 0.14.0 | 1.24 | `bulk` 1.24, `insert` 1.86, `search` 0.98 | An R*-tree |
| [`salsa20`](salsa20#speed) | `crypto_secretbox` 0.1.1, `salsa20` 0.11.0 | 2.72 | `secretbox` 2.30, `stream` 3.14 | Salsa20, XSalsa20 and the secretbox of NaCl |
| [`scale`](scale#speed) | `parity-scale-codec` 3.8.0 | 1.21 | `read` 1.12, `write` 1.30 | The SCALE of Polkadot |
| [`seahash`](seahash#speed) | `seahash` 4.1.0 | 1.00 | `hash` 1.00 | A fast, non-cryptographic hash |
| [`security`](security#speed) | `unicode-security` 0.1.3 | 1.26 | `level` 1.06, `skeleton` 1.46 | Finds identifiers that cannot be told apart by eye (UTS #39) |
| [`segment_tree`](segment_tree#speed) | `ac-library-rs` 0.2.0 | 0.83 | `fenwick` 0.83, `join` 1.11, `lazy` 0.78 | Sums, minimums and the like over any part of a list that changes |
| [`segmentation`](segmentation#speed) | `unicode-segmentation` 1.14.0 | 1.35 | `sentences` 1.35, `words` 1.81, `words_ascii` 1.02 | Word and sentence boundaries |
| [`selectors`](selectors#speed) | `scraper` 0.27.0 | 1.11 | `select` 1.11 | Finds nodes in a tree with CSS selectors |
| [`shellexpand`](shellexpand#speed) | `shellexpand` 3.1.2 | 1.02 | `expand` 1.02 | Expands `~`, `$NAME` and `${NAME:-default}` |
| [`shlex`](shlex#speed) | `shlex` 1.3.0 | 1.87 | `join` 2.08, `split` 1.66 | Splits text into words by the rules of the shell, and quotes words |
| [`slug`](slug#speed) | `slug` 0.1.6 | 0.87 | `slugify` 0.87 | Makes a name for a URL out of a title |
| [`smallvec`](smallvec#speed) | `smallvec` 1.16.7 | 0.80 | `push` 0.91, `spill` 0.68 | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| [`smawk`](smawk#speed) | `smawk` 0.3.3 | 0.89 | `online` 0.89 | Finds where the minimum of each column of a totally monotone matrix is, in linear time |
| [`sourcemap`](sourcemap#speed) | `sourcemap` 9.3.2 | 1.68 | `lookup` 1.45, `parse` 1.90 | Reads and writes source maps, the tables that lead from places in minified JavaScript or CSS to the original |
| [`spdx`](spdx#speed) | `spdx` 0.13.8 | 1.19 | `allows` 1.19 | Reads licence expressions and checks whether the licences you accept are enough |
| [`stats`](stats#speed) | `statrs` 0.19.1 | 1.09 | `gamma_p` 1.00, `normal_cdf` 1.57, `student_quantile` 1.09 | The density, cumulative probability, quantiles, mean and variance of 22 distributions (normal, gamma, beta, t, F, binomial, Poisson and others), and the gamma, beta and error functions with their inverses |
| [`stemmer`](stemmer#speed) | `rust-stemmers` 1.2.0 | 1.34 | `english` 1.34 | Strips the endings of words so that a search can group them (Snowball) |
| [`stringprep`](stringprep#speed) | `stringprep` 0.1.5 | 0.94 | `saslprep` 0.94 | Normalizes names and passwords for authentication and XMPP |
| [`strsim`](strsim#speed) | `strsim` 0.11.1 | 2.30 | `damerau` 2.34, `jaro_winkler` 2.30, `levenshtein` 1.42 | How similar two strings are |
| [`structured_fields`](structured_fields#speed) | `sfv` 0.17.0 | 1.22 | `dictionary` 1.22 | The syntax that newer HTTP headers share (RFC 9651) |
| [`succinct`](succinct#speed) | `sucds` 0.11.0 | 1.21 | `elias_fano` 2.25, `rank_select` 1.21, `wavelet` 0.99 | Bits with counting, sorted numbers and wavelet matrices in hardly more room than they need |
| [`suffix_array`](suffix_array#speed) | `divsufsort` 2.0.0 | 1.19 | `sort` 1.19 | Sorts all endings of a text, to find any piece of it |
| [`terminfo`](terminfo#speed) | `terminfo` 0.9.0 | 2.35 | `expand` 2.19, `parse` 2.50 | Reads the table of what a terminal can do (compiled terminfo), and fills in the control strings for moving the cursor, setting colours and so on |
| [`textwrap`](textwrap#speed) | `textwrap` 0.16.4 | 1.53 | `first_fit` 1.36, `optimal_fit` 1.71 | Wraps paragraphs |
| [`tiff`](tiff#speed) | `tiff` 0.11.3 | 1.30 | `read` 1.30 | Reads TIFF and BigTIFF images |
| [`tinytemplate`](tinytemplate#speed) | `tinytemplate` 1.2.1 | 1.17 | `render` 1.17 | Small templates with only branches and loops |
| [`tree`](tree#speed) | `termtree` 1.0.0 | 1.57 | `show` 1.57 | Trees drawn with box characters |
| [`truncate`](truncate#speed) | `unicode-truncate` 2.0.1 | 0.96 | `end` 0.96 | Cuts and pads text by display width |
| [`ttf`](ttf#speed) | `ttf-parser` 0.25.1 | 0.92 | `outline` 0.92 | Reads the metrics, names, character map and glyph outlines of TrueType and OpenType fonts |
| [`twofish`](twofish#speed) | `twofish` 0.8.0 | 56.90 | `cbc` 56.90 | Twofish |
| [`ucd`](ucd#speed) | `unicode-ident` 1.0.27, `unicode-script` 0.5.9 | 2.68 | `identifiers` 0.61, `script` 4.74 | General category, script, and whether a character can be part of an identifier |
| [`ulid`](ulid#speed) | `ulid` 3.0.0 | 1.25 | `format` 1.31, `parse` 1.18 | 128-bit identifiers that sort by time |
| [`unescaper`](unescaper#speed) | `unescaper` 0.2.0 | 4.13 | `unescape` 4.13 | Turns `\n`, `\x41`, `\u{1f600}`, `\101` and the like back into the characters they stand for |
| [`union_find`](union_find#speed) | `ena` 0.14.4 | 1.05 | `union` 1.05 | A disjoint-set structure with a value for each set |
| [`unit_prefix`](unit_prefix#speed) | `unit-prefix` 0.5.2 | 1.01 | `decimal` 1.01 | Prefixes such as `k` and `Mi` |
| [`version`](version#speed) | `version-compare` 0.2.2 | 3.80 | `compare` 3.80 | Compares version numbers that have no fixed form |
| [`wildmatch`](wildmatch#speed) | `wildmatch` 2.7.0 | 1.44 | `matches` 1.44 | Matching with only `*` and `?` |
| [`winnow`](winnow#speed) | `winnow` 1.0.5 | 1.13 | `sum` 1.13 | Parsers for a syntax, built by combining small ones |
| [`y4m`](y4m#speed) | `y4m` 0.8.0 | 1.13 | `copy` 1.13 | Uncompressed video (YUV4MPEG2) |
| [`z85`](z85#speed) | `z85` 3.0.7 | 1.49 | `decode` 1.91, `encode` 1.07 | The Base85 of ZeroMQ |
| [`zerotrie`](zerotrie#speed) | `zerotrie` 0.2.5 | 1.97 | `build` 3.04, `get` 0.90 | A map from texts to numbers in a few bytes, read in place |
| [`zopfli`](zopfli#speed) | `zopfli` 0.8.4 | 1.00 | `deflate` 1.00 | Takes its time to make Deflate, zlib or gzip data as small as it can |
<!-- /results -->

## Other packages compared with Rust

These are not ports of a crate, but do the same work as one. The programs and machines differ from those above, and are described behind each link.

| Package | Compared with | Speed | What was measured |
| --- | --- | ---: | --- |
| [`rigid`](rigid#speed) | Rapier | 9.3–12.9 | Rigid bodies in 2D, on one thread |
| | Rapier | 9.8–11.8 | Rigid bodies in 3D, on one thread |
| | Voxel shapes in Rapier | 190 | Breakable voxels, on one thread |
| [`sand`](sand#speed) | sandengine | 13–42 | Falling particles, on one thread |
| [`wasm`](wasm#speed) | Wasmtime | 1.80 | The run time of 97 programs, as a geometric mean |
| | Wasmer | 1.79 | The same programs |
| [`wasm_bind`](wasm_bind#speed) | `wasm-bindgen` | 0.14–11 | 12 kinds of calls between JavaScript and Wasm |
| [`wit_bind`](wit_bind#speed) | `wit-bindgen` | 0.39–1.25 | 12 kinds of calls between two components, Blood to Blood against Rust to Rust |

## Packages not compared with Rust

- [`cff`](cff), [`http_text`](http_text), [`ifd`](ifd), [`json_place`](json_place), [`json_value`](json_value), [`outline`](outline) and [`packed`](packed) hold parts that the ports share. Except for `packed`, which works while compiling, they are measured as part of the ports that use them.
- [`flatbuffers`](flatbuffers#speed), [`parquet_columns`](parquet_columns#speed), [`pixelmatch`](pixelmatch#speed), [`png`](png#speed), [`ripple`](ripple#speed), [`snapshot`](snapshot#speed) and [`sqlite`](sqlite#speed) are compared with what they come from, in C, C++ or MoonBit.
- [`kv_store`](kv_store) and [`plan`](plan) have not been measured.
