# Porting the top crates of crates.io to Blood

[`crates/`](crates) holds ports of top crates from crates.io that neither `std` nor the official `pkg/*` packages of Blood 0.0.22 provide. There are 156 so far. Rust is not needed at run time: it is only used to compare against the original crates.

- [Ranks and selection](#ranks-and-selection)
- [Ported crates](#ported-crates)
- [Crates that Blood already covers](#crates-that-blood-already-covers)
- [Crates not ported yet](#crates-not-ported-yet)
- [Comparing with the original crates](#comparing-with-the-original-crates)
- [Licences](#licences)

How to use each port, and how it differs from the original crate, is described by area. Every example there runs as a test.

- [Strings, iteration, numbers and random numbers](crates/notes/base.md) (43 crates)
- [Web, configuration, serde formats and symbol names](crates/notes/web.md) (13 crates)
- [Data formats and HTTP](crates/notes/formats.md) (20 crates)
- [Text processing, display and templates](crates/notes/strings.md) (20 crates)
- [Data structures, statistics, geometry and language tags](crates/notes/data.md) (16 crates)
- [Image, audio and document files](crates/notes/media.md) (14 crates)
- [Cryptography, hashes and encodings](crates/notes/crypto.md) (30 crates)

## Ranks and selection

Ranks are by downloads in the last 90 days, as of 2026-12-24 (`sort=recent-downloads` on crates.io). Ranks 1 to 1000 were gone through from the top, then more were added from ranks 1001 to 3000.

These were left out:

- Crates whose features `std` or `pkg/*` already has ([list](#crates-that-blood-already-covers))
- Crates for the Rust language or compiler (`syn`, `thiserror`, `pin-project` and others)
- Bridges to an operating system or C library (`libc`, `windows-sys`, `openssl-sys`, `objc2` and others)
- Crates tied to a remote service or a large runtime (`aws-sdk-*`, `tokio`, `wasmparser` and others)

The ports do not copy the original APIs. They follow Blood conventions, with default arguments, `fails`, slices and closures. The module name is `playground.<file name>`.

[`heck`](crates/heck) is a package of its own, which other projects can add without the rest of this repository. Its module name is `heck`. The rest cannot be added as a dependency at the moment: Blood 0.0.22 does not find a neighbouring package when the package that needs it is at the root of a Git repository.

## Ported crates

| Rank | Crate | Module | What it does |
| ---: | --- | --- | --- |
| 19 | [`itertools`](crates/notes/base.md) | `playground.itertools` | Adjacent items, combinations, permutations and handling of duplicates |
| 33 | [`smallvec`](crates/notes/base.md) | `playground.smallvec` | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| 34 | [`shlex`](crates/notes/base.md) | `playground.shlex` | Splits text into words by the rules of the shell, and quotes words |
| 35 | [`winnow`](crates/notes/base.md) | `playground.winnow` | Parsers for a syntax, built by combining small ones |
| 39 | [`heck`](crates/heck) | `heck` | Changes the case style of names |
| 101 | [`icu_normalizer`](crates/notes/base.md) | `playground.normalization` | NFC, NFD, NFKC and NFKD |
| 113 | [`strsim`](crates/notes/base.md) | `playground.strsim` | How similar two strings are |
| 138 | [`tinyvec`](crates/notes/base.md) | `playground.smallvec` | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| 160 | [`nom`](crates/notes/base.md) | `playground.winnow` | Parsers for a syntax, built by combining small ones |
| 230 | [`arrayvec`](crates/notes/base.md) | `playground.smallvec` | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| 232 | [`unicode-segmentation`](crates/notes/base.md) | `playground.segmentation` | Word and sentence boundaries |
| 266 | [`unicode-normalization`](crates/notes/base.md) | `playground.normalization` | NFC, NFD, NFKC and NFKD |
| 267 | [`encoding_rs`](crates/notes/base.md) | `playground.encoding` | Reads and writes the 39 character encodings of the WHATWG standard |
| 279 | [`half`](crates/notes/base.md) | `playground.half` | 16-bit floating point numbers (IEEE 754 binary16 and bfloat16) |
| 307 | [`aes`](crates/notes/crypto.md) | `playground.aes` | The AES-128, 192 and 256 block ciphers |
| 314 | [`rand_pcg`](crates/notes/base.md) | `playground.rng` | Random numbers that give the same sequence for the same seed |
| 317 | [`num-complex`](crates/notes/base.md) | `playground.complex` | Complex numbers |
| 318 | [`unicode-xid`](crates/notes/base.md) | `playground.ucd` | General category, script, and whether a character can be part of an identifier |
| 352 | [`unicode-bidi`](crates/notes/base.md) | `playground.bidi` | Reorders lines that mix in text written from right to left |
| 382 | [`rustc-demangle`](crates/notes/web.md) | `playground.demangle` | Turns Rust symbol names back into readable form |
| 392 | [`unicode-properties`](crates/notes/base.md) | `playground.ucd` | General category, script, and whether a character can be part of an identifier |
| 414 | [`rand_xorshift`](crates/notes/base.md) | `playground.rng` | Random numbers that give the same sequence for the same seed |
| 417 | [`ctr`](crates/notes/crypto.md) | `playground.cipher` | Modes for block ciphers |
| 429 | [`crc`](crates/notes/base.md) | `playground.crc` | CRCs from 3 to 64 bits wide |
| 437 | [`stringprep`](crates/notes/base.md) | `playground.stringprep` | Normalizes names and passwords for authentication and XMPP |
| 457 | [`bs58`](crates/notes/base.md) | `playground.bs58` | Base58, and Base58Check with its checksum |
| 472 | [`borsh`](crates/notes/formats.md) | `playground.borsh` | The Borsh of NEAR and Solana |
| 498 | [`bincode`](crates/notes/web.md) | `playground.bincode` | The binary data that Rust programs write with serde |
| 501 | [`weezl`](crates/notes/base.md) | `playground.lzw` | The LZW compression of GIF and TIFF |
| 531 | [`tinytemplate`](crates/notes/strings.md) | `playground.tinytemplate` | Small templates with only branches and loops |
| 544 | [`humantime`](crates/notes/base.md) | `playground.humantime` | Reads and writes durations such as `1h 30m` |
| 548 | [`cbc`](crates/notes/crypto.md) | `playground.cipher` | Modes for block ciphers |
| 564 | [`markup5ever`](crates/notes/web.md) | `playground.html` | Parses HTML into a tree by the same rules as browsers, and writes it back out |
| 569 | [`html5ever`](crates/notes/web.md) | `playground.html` | Parses HTML into a tree by the same rules as browsers, and writes it back out |
| 588 | [`textwrap`](crates/notes/base.md) | `playground.textwrap` | Wraps paragraphs |
| 596 | [`zopfli`](crates/notes/media.md) | `playground.zopfli` | Takes its time to make Deflate, zlib or gzip data as small as it can |
| 615 | [`approx`](crates/notes/base.md) | `playground.approx` | Whether two floating point numbers are about equal |
| 648 | [`color_quant`](crates/notes/base.md) | `playground.color_quant` | Reduces the colours of an image to 256 or fewer (NeuQuant) |
| 661 | [`tiff`](crates/notes/media.md) | `playground.tiff` | Reads TIFF and BigTIFF images |
| 673 | [`email_address`](crates/notes/base.md) | `playground.email` | Validates email addresses and splits them into parts |
| 699 | [`float-cmp`](crates/notes/base.md) | `playground.approx` | Whether two floating point numbers are about equal |
| 704 | [`jsonschema`](crates/notes/formats.md) | `playground.json_schema` | Checks a JSON value against the rules of a JSON Schema (draft 2020-12) and returns where rules are broken |
| 715 | [`cssparser`](crates/notes/web.md) | `playground.css` | The tokens of CSS, its rules and declarations, and `2n+1` |
| 717 | [`ttf-parser`](crates/notes/media.md) | `playground.ttf` | Reads the metrics, names, character map and glyph outlines of TrueType and OpenType fonts |
| 718 | [`cobs`](crates/notes/base.md) | `playground.cobs` | Turns bytes into bytes without zeros |
| 724 | [`postcard`](crates/notes/web.md) | `playground.bincode` | The binary data that Rust programs write with serde |
| 730 | [`iri-string`](crates/notes/formats.md) | `playground.iri` | Reads the URIs of RFC 3986 and the IRIs of RFC 3987, resolves relative references and normalizes |
| 733 | [`rand_xoshiro`](crates/notes/base.md) | `playground.rng` | Random numbers that give the same sequence for the same seed |
| 735 | [`fax`](crates/notes/media.md) | `playground.fax` | Reads and writes the black and white images of fax machines (CCITT Group 3 and Group 4) |
| 751 | [`plist`](crates/notes/formats.md) | `playground.plist` | Reads and writes the settings files of Apple (plist), both as XML and in binary form |
| 791 | [`selectors`](crates/notes/web.md) | `playground.selectors` | Finds nodes in a tree with CSS selectors |
| 794 | [`bzip2`](crates/notes/base.md) | `playground.bzip2` | Compresses and decompresses bzip2 |
| 795 | [`termtree`](crates/notes/strings.md) | `playground.tree` | Trees drawn with box characters |
| 799 | [`json-patch`](crates/notes/web.md) | `playground.json_patch` | Makes and applies JSON patches (RFC 6902, and Merge Patch, RFC 7396) |
| 804 | [`rand_distr`](crates/notes/base.md) | `playground.distr` | Normal, gamma, Poisson and other distributions, and weighted choice |
| 817 | [`jsonptr`](crates/notes/web.md) | `playground.json_patch` | Points at places inside JSON in the form `/a/0/b` (RFC 6901) |
| 833 | [`annotate-snippets`](crates/notes/strings.md) | `playground.diagnostic` | Error reports that point at places in the source text |
| 845 | [`multer`](crates/notes/formats.md) | `playground.multipart` | Reads multipart/form-data, which browsers use to send files |
| 847 | [`ndarray`](crates/notes/base.md) | `playground.ndarray` | Multi-dimensional arrays |
| 854 | [`cfb`](crates/notes/media.md) | `playground.cfb` | Reads and writes compound files (the container of DOC, XLS, MSG and MSI) |
| 857 | [`unicode-linebreak`](crates/notes/base.md) | `playground.linebreak` | Where a line may be broken (UAX #14) |
| 861 | [`salsa20`](crates/notes/crypto.md) | `playground.salsa20` | Salsa20, XSalsa20 and the secretbox of NaCl |
| 906 | [`unicode-truncate`](crates/notes/base.md) | `playground.truncate` | Cuts and pads text by display width |
| 912 | [`http-range-header`](crates/notes/formats.md) | `playground.http_range` | Reads the `Range` header and turns it into ranges for the size of the file |
| 928 | [`ryu-js`](crates/notes/base.md) | `playground.js_number` | Writes numbers the way JavaScript does |
| 929 | [`seahash`](crates/notes/base.md) | `playground.seahash` | A fast, non-cryptographic hash |
| 933 | [`cesu8`](crates/notes/web.md) | `playground.cesu8` | CESU-8, and the modified UTF-8 that Java class files and JNI use |
| 938 | [`data-url`](crates/notes/formats.md) | `playground.data_url` | Reads `data:` URLs by the same rules as browsers (WHATWG) |
| 940 | [`resolv-conf`](crates/notes/web.md) | `playground.resolv_conf` | Reads `/etc/resolv.conf`: which name servers to ask, and how |
| 957 | [`smawk`](crates/notes/base.md) | `playground.smawk` | Finds where the minimum of each column of a totally monotone matrix is, in linear time |
| 967 | [`sketches-ddsketch`](crates/notes/base.md) | `playground.ddsketch` | Estimates quantiles in little memory |
| 968 | [`unicode-script`](crates/notes/base.md) | `playground.ucd` | General category, script, and whether a character can be part of an identifier |
| 970 | [`version-compare`](crates/notes/strings.md) | `playground.version` | Compares version numbers that have no fixed form |
| 988 | [`unit-prefix`](crates/notes/base.md) | `playground.unit_prefix` | Prefixes such as `k` and `Mi` |
| 1057 | [`rust-ini`](crates/notes/formats.md) | `playground.ini` | INI files |
| 1058 | [`Inflector`](crates/notes/strings.md) | `playground.inflector` | English plurals, singulars and ordinals, and the names of tables, classes and foreign keys |
| 1061 | [`rangemap`](crates/notes/data.md) | `playground.rangemap` | Maps and sets keyed by ranges |
| 1065 | [`jsonpath-rust`](crates/notes/formats.md) | `playground.jsonpath` | Picks values, or where they are, out of JSON with JSONPath (RFC 9535) |
| 1148 | [`hdrhistogram`](crates/notes/data.md) | `playground.hdr` | A histogram that counts values over a wide range with a fixed number of significant digits |
| 1154 | [`ron`](crates/notes/formats.md) | `playground.ron` | Reads and writes RON, the notation for Rust data, as a tree of named values |
| 1194 | [`ulid`](crates/notes/crypto.md) | `playground.ulid` | 128-bit identifiers that sort by time |
| 1223 | [`blowfish`](crates/notes/crypto.md) | `playground.blowfish` | Blowfish |
| 1237 | [`y4m`](crates/notes/media.md) | `playground.y4m` | Uncompressed video (YUV4MPEG2) |
| 1269 | [`deunicode`](crates/notes/strings.md) | `playground.deunicode` | Turns any character into ASCII that reads much the same |
| 1295 | [`bech32`](crates/notes/crypto.md) | `playground.bech32` | Bech32, Bech32m and segwit addresses |
| 1298 | [`rstar`](crates/notes/data.md) | `playground.rtree` | An R*-tree |
| 1321 | [`json5`](crates/notes/formats.md) | `playground.json5` | JSON for writing by hand |
| 1339 | [`terminfo`](crates/notes/media.md) | `playground.terminfo` | Reads the table of what a terminal can do (compiled terminfo), and fills in the control strings for moving the cursor, setting colours and so on |
| 1347 | [`ena`](crates/notes/data.md) | `playground.union_find` | A disjoint-set structure with a value for each set |
| 1381 | [`shellexpand`](crates/notes/strings.md) | `playground.shellexpand` | Expands `~`, `$NAME` and `${NAME:-default}` |
| 1384 | [`publicsuffix`](crates/notes/web.md) | `playground.public_suffix` | Where the part of a domain that anyone can register under ends |
| 1416 | [`cassowary`](crates/notes/data.md) | `playground.cassowary` | Solves linear constraints of different strengths |
| 1424 | [`handlebars`](crates/notes/strings.md) | `playground.handlebars` | Handlebars templates |
| 1428 | [`caseless`](crates/notes/strings.md) | `playground.caseless` | Compares while ignoring case, as Unicode defines it |
| 1429 | [`ecb`](crates/notes/crypto.md) | `playground.cipher` | Modes for block ciphers |
| 1431 | [`des`](crates/notes/crypto.md) | `playground.des` | DES and 3DES |
| 1446 | [`deltae`](crates/notes/data.md) | `playground.lab` | How different two colours look (CIEDE2000, CIE94, CMC and CIE76), and conversion between L\*a\*b\*, LCh and XYZ |
| 1449 | [`serde_qs`](crates/notes/formats.md) | `playground.nested_query` | Converts between nested query strings such as `a[b][]=1` and `std.json.Value` |
| 1465 | [`serde_json_canonicalizer`](crates/notes/formats.md) | `playground.json_canonical` | The canonical form of RFC 8785 |
| 1484 | [`ripemd`](crates/notes/crypto.md) | `playground.ripemd` | RIPEMD-160 |
| 1534 | [`num-format`](crates/notes/strings.md) | `playground.num_format` | Digit grouping for 542 locales |
| 1563 | [`ixdtf`](crates/notes/media.md) | `playground.iso8601` | Reads date-times with the annotations of RFC 9557 (time zone, calendar) |
| 1598 | [`quoted_printable`](crates/notes/crypto.md) | `playground.quoted_printable` | An encoding for the bodies of emails |
| 1603 | [`rust-stemmers`](crates/notes/strings.md) | `playground.stemmer` | Strips the endings of words so that a search can group them (Snowball) |
| 1669 | [`primal-check`](crates/notes/data.md) | `playground.primes` | Primality tests for 64-bit integers (never wrong), factorization, and detection of perfect powers |
| 1679 | [`statrs`](crates/notes/data.md) | `playground.stats` | The density, cumulative probability, quantiles, mean and variance of 22 distributions (normal, gamma, beta, t, F, binomial, Poisson and others), and the gamma, beta and error functions with their inverses |
| 1726 | [`unic-langid`](crates/notes/data.md) | `playground.langid` | Reads language tags such as `zh-Hant-TW` (BCP 47), writes them in canonical form, matches them, and fills in the missing parts (CLDR 44) |
| 1736 | [`parity-scale-codec`](crates/notes/formats.md) | `playground.scale` | The SCALE of Polkadot |
| 1741 | [`bimap`](crates/notes/data.md) | `playground.bimap` | A one-to-one table that can be looked up by the value on either side |
| 1841 | [`aes-gcm-siv`](crates/notes/crypto.md) | `playground.gcm_siv` | Authenticated encryption that holds up better when a nonce is reused (RFC 8452) |
| 1877 | [`murmur3`](crates/notes/crypto.md) | `playground.murmur3` | The 32-bit version of MurmurHash3 and its 128-bit version for x64 |
| 1901 | [`ccm`](crates/notes/crypto.md) | `playground.cipher` | CCM, which also authenticates |
| 1915 | [`rlp`](crates/notes/formats.md) | `playground.rlp` | The RLP of Ethereum |
| 1948 | [`email-encoding`](crates/notes/crypto.md) | `playground.mail_word` | Puts Japanese and other non-ASCII text into email headers (RFC 2047) |
| 1961 | [`cmac`](crates/notes/crypto.md) | `playground.cipher` | Authentication codes made with a block cipher |
| 1993 | [`robust`](crates/notes/data.md) | `playground.robust` | Decides the orientation of points, and whether a point is inside a circle or sphere, without being misled by rounding errors (Shewchuk's predicates) |
| 2024 | [`crypto_secretbox`](crates/notes/crypto.md) | `playground.salsa20` | Salsa20, XSalsa20 and the secretbox of NaCl |
| 2034 | [`bcrypt`](crates/notes/crypto.md) | `playground.blowfish` | Password hashes |
| 2116 | [`slug`](crates/notes/strings.md) | `playground.slug` | Makes a name for a URL out of a title |
| 2128 | [`pretty`](crates/notes/strings.md) | `playground.pretty` | A pretty printer that chooses where to break lines to fit a width (Wadler's method) |
| 2156 | [`unsigned-varint`](crates/notes/crypto.md) | `playground.multibase` | Variable-length numbers, 7 bits at a time |
| 2172 | [`string-interner`](crates/notes/data.md) | `playground.interner` | Gives equal strings the same small number |
| 2188 | [`spdx`](crates/notes/media.md) | `playground.spdx` | Reads licence expressions and checks whether the licences you accept are enough |
| 2208 | [`iso8601`](crates/notes/media.md) | `playground.iso8601` | Reads ISO 8601 dates (calendar, week and ordinal), times and durations |
| 2210 | [`unicode-security`](crates/notes/strings.md) | `playground.security` | Finds identifiers that cannot be told apart by eye (UTS #39) |
| 2211 | [`linkify`](crates/notes/strings.md) | `playground.linkify` | The ranges of URLs and email addresses in text |
| 2225 | [`maxminddb`](crates/notes/media.md) | `playground.maxminddb` | Looks up the country or organization of an IP address in `.mmdb` files such as GeoLite2 |
| 2274 | [`graphql-parser`](crates/notes/web.md) | `playground.graphql` | Reads and writes GraphQL queries and schemas |
| 2279 | [`pretty-hex`](crates/notes/strings.md) | `playground.pretty_hex` | Shows bytes in hexadecimal with addresses and characters |
| 2310 | [`priority-queue`](crates/notes/data.md) | `playground.priority_queue` | A priority queue whose waiting items can be found by key, given another priority or removed |
| 2350 | [`aes-kw`](crates/notes/crypto.md) | `playground.cipher` | Wraps one key with another (RFC 3394 and 5649) |
| 2353 | [`bson`](crates/notes/formats.md) | `playground.bson` | The documents of MongoDB |
| 2398 | [`http-auth`](crates/notes/formats.md) | `playground.http_auth` | Reads `WWW-Authenticate` and makes the answers for Basic and Digest (MD5, SHA-256, `-sess`, `auth-int`, `userhash`) |
| 2418 | [`ropey`](crates/notes/data.md) | `playground.rope` | A string suited to editing long documents |
| 2420 | [`sfv`](crates/notes/formats.md) | `playground.structured_fields` | The syntax that newer HTTP headers share (RFC 9651) |
| 2440 | [`roff`](crates/notes/strings.md) | `playground.roff` | Builds man pages |
| 2464 | [`wildmatch`](crates/notes/strings.md) | `playground.wildmatch` | Matching with only `*` and `?` |
| 2471 | [`etagere`](crates/notes/data.md) | `playground.atlas` | Allocates small rectangles inside a large area, in shelves |
| 2519 | [`multihash`](crates/notes/crypto.md) | `playground.multibase` | Hashes prefixed with their kind and length |
| 2562 | [`multibase`](crates/notes/crypto.md) | `playground.multibase` | Encodings whose first character tells the base |
| 2610 | [`sourcemap`](crates/notes/media.md) | `playground.sourcemap` | Reads and writes source maps, the tables that lead from places in minified JavaScript or CSS to the original |
| 2611 | [`nanoid`](crates/notes/crypto.md) | `playground.nanoid` | Short random identifiers that are safe in URLs |
| 2653 | [`cityhash-rs`](crates/notes/crypto.md) | `playground.cityhash` | The 128-bit version of CityHash |
| 2659 | [`bip39`](crates/notes/crypto.md) | `playground.bip39` | Turns random numbers into a list of English words |
| 2726 | [`z85`](crates/notes/crypto.md) | `playground.z85` | The Base85 of ZeroMQ |
| 2763 | [`bm25`](crates/notes/data.md) | `playground.bm25` | Ranks documents by how well they match the words of a query (Okapi BM25) |
| 2766 | [`natord`](crates/notes/strings.md) | `playground.natord` | Compares the numbers inside names by value |
| 2795 | [`unescaper`](crates/notes/strings.md) | `playground.unescaper` | Turns `\n`, `\x41`, `\u{1f600}`, `\101` and the like back into the characters they stand for |
| 2806 | [`base62`](crates/notes/crypto.md) | `playground.multibase` | Writes numbers briefly, with letters and digits only |
| 2834 | [`mailparse`](crates/notes/formats.md) | `playground.mail` | Reads the headers, MIME tree, bodies, dates and address lists of emails |
| 2837 | [`cvss`](crates/notes/media.md) | `playground.cvss` | Reads the notation of CVSS 2.0, 3.0, 3.1 and 4.0, the severity of vulnerabilities, and computes the score |
| 2843 | [`cfb-mode`](crates/notes/crypto.md) | `playground.cipher` | Modes for block ciphers |
| 2862 | [`json-strip-comments`](crates/notes/formats.md) | `playground.json_comments` | Blanks out comments and trailing commas in the JSON of configuration files |
| 2872 | [`twofish`](crates/notes/crypto.md) | `playground.twofish` | Twofish |
| 2882 | [`totp-rs`](crates/notes/crypto.md) | `playground.otp` | The 6-digit codes of authenticator apps (HOTP and TOTP) |
| 2889 | [`ogg`](crates/notes/media.md) | `playground.ogg` | The Ogg container |

## Crates that Blood already covers

| Crates | Where in Blood |
| --- | --- |
| `serde`, `serde_json`, `toml`, `csv`, `ciborium`, `rmp`, `quick-xml`, `serde_yaml`, `prost` | `std.json`, `pkg/toml`, `pkg/csv`, `pkg/cbor`, `pkg/msgpack`, `pkg/xml`, `pkg/yaml`, `pkg/proto` |
| `arrow`, `parquet`, `flatbuffers` | `pkg/arrow`, `pkg/parquet`. For FlatBuffers, [`flatbuffers`](flatbuffers.blood) in this repository |
| `flate2`, `zstd`, `brotli`, `lz4_flex`, `xz2`, `snap`, `tar`, `zip` | `std.compress`, `pkg/brotli`, `pkg/lz4`, `pkg/xz`, `pkg/snappy`, `pkg/tar`, `pkg/zip` |
| `sha1`, `sha2`, `sha3`, `md-5`, `blake2`, `blake3`, `hmac`, `hkdf`, `pbkdf2`, `argon2`, `scrypt`, `aes-gcm`, `chacha20poly1305`, `ed25519-dalek`, `x25519-dalek` | `std.crypto`, `std.hash` |
| `siphasher`, `twox-hash`, `crc32fast`, `fnv`, `ahash`, `rapidhash` | `std.hash`, `std.crypto` |
| `base64`, `hex`, `data-encoding`, `percent-encoding`, `url`, `idna`, `uuid`, `mime`, `mime_guess`, `infer` | `std.enc`, `std.url`, `std.uuid`, `std.mime` |
| `regex`, `fancy-regex`, `aho-corasick`, `memchr`, `bstr`, `unicode-width` | `pkg/regex`, `std.bytes`, `std.text`, `std.unicode` |
| `indexmap`, `linked-hash-map`, `bitflags`, `fixedbitset`, `bit-set`, `slab`, `slotmap`, `bumpalo`, `petgraph`, `lru`, `moka` | `std.map`, `std.bit`, `std.slot_map`, `std.arena`, `pkg/graph`, `pkg/cache` |
| `num-bigint`, `num-rational`, `fraction`, `rust_decimal`, `bigdecimal`, `glam`, `euclid`, `matrixmultiply`, `ordered-float` | `std.bigint`, `pkg/rational`, `pkg/decimal`, `pkg/math`, `pkg/blas`. For sorting floats, `std.slice.sort_f64` |
| `chrono`, `time`, `jiff`, `chrono-tz`, `cron` | `std.time`, `pkg/time`, `pkg/schedule` |
| `http`, `httparse`, `hyper`, `h2`, `axum`, `matchit`, `cookie`, `httpdate`, `reqwest`, `tungstenite`, `rustls`, `jsonwebtoken`, `tonic` | `pkg/http`, `std.ws`, `pkg/tls`, `pkg/jwt`, `pkg/grpc` |
| `clap`, `getopts`, `pico-args`, `dotenvy`, `tracing`, `env_logger`, `opentelemetry`, `prometheus` | `std.cli`, `pkg/config`, `std.log`, `pkg/log`, `pkg/otel`, `pkg/metrics` |
| `globset`, `ignore`, `walkdir`, `similar`, `diffy`, `semver`, `ipnet`, `notify` | `pkg/walk`, `pkg/diff`, `pkg/semver`, `pkg/trie`, `pkg/watch` |
| `png`, `gif`, `image`, `image-webp`, `zune-jpeg`, `imagesize`, `qoi`, `hound`, `usvg`, `resvg` | `pkg/image`, `pkg/audio`, `pkg/svg` |
| `pulldown-cmark`, `pest`, `logos`, `crossterm`, `termcolor`, `yansi`, `vte`, `ratatui` | `pkg/md`, `pkg/grammar`, `pkg/terminal`, `pkg/ansi`, `pkg/vt`, `pkg/tui` |
| `rusqlite`, `tokio-postgres`, `sqlx`, `redis` | `pkg/bsqlite`, `pkg/pg`, `pkg/sql`, `pkg/redis` |
| `gimli`, `object`, `addr2line` | `pkg/binfmt` (only ELF and the line numbers of DWARF) |
| `rayon`, `crossbeam`, `parking_lot`, `proptest`, `criterion`, `insta` | `std.tasks`, `std.sync`, `std.draw`, `blood test`, `blood bench` |

## Crates not ported yet

These look portable but have not been started.

| Rank | Crates | What they do |
| ---: | --- | --- |
| 466, 507, 522, 738 | `p256`, `x509-parser`, `rsa`, `p384` | Elliptic curve and RSA keys, and the contents of certificates. `pkg/tls` only has the verification and signing that TLS needs |
| 491 | `moxcms` | Colour conversion with ICC profiles |
| 753, 768, 1506 | `read-fonts`, `skrifa`, `rustybuzz` | Hinting of font outlines, and shaping of text |
| 882 | `hickory-proto` | DNS messages |
| 963 | `cpp_demangle` | C++ symbol names |
| 1163 | `urlpattern` | Matching URLs against patterns |
| 1197 | `ico` | Windows icons |
| 1404 | `deflate64` | Deflate with a 64 KiB window |
| 1642 | `tabled` | Tables drawn with characters |
| 1819 | `tiktoken-rs` | The tokenizer of OpenAI |
| 1940, 2828 | `calamine`, `rust_xlsxwriter` | Excel files |
| 1953, 1967 | `fluent-langneg`, `intl_pluralrules` | Choosing a language, and plural rules |
| 2248, 2454, 2498 | `lyon_geom`, `geographiclib-rs`, `geo` | Curves, geodesics and the shapes of maps |
| 2314 | `kamadak-exif` | Exif data of photos |
| 2686 | `sqlformat` | Formatting SQL |
| 2805 | `qrcodegen` | Making QR codes |

## Comparing with the original crates

```sh
just crates-test                     # Blood tests, the examples in the notes, and the comparison
python3 tests/crates/check.py html   # compare only the ones you pick
just crates-tables                   # regenerate the *_data.blood files
```

[A Python script](tests/crates/check.py) generates the inputs and gives the same ones to [a program that calls the original crates](tests/crates/src/main.rs) and [a program that calls the Blood versions](crates/oracle.blood), then compares the outputs. There are about 1.37 million inputs. The random seed is fixed, so the inputs are always the same. Rust and Python 3 are required.

About 40,000 of the outputs are not byte-for-byte equal but count as a match. Floating point results may differ in the last few digits. Where the original crate has a mistake or departs from the specification, the port follows the specification and the notes say so under "Differences". Those parts are either left out of the comparison, or compared after correcting the output of the original.

Tables such as character properties and encodings are in the `*_data.blood` files. They are generated from [crates with pinned versions](tests/crates/Cargo.toml) and are not edited by hand.

## Licences

Ported files are under the licences of the original crates. See [the licence and copyright notice of each crate](licenses/crates.md). `css.blood`, `selectors.blood` and `priority_queue.blood` are under [MPL-2.0](licenses/MPL-2.0.txt).
