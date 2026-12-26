# Porting the top crates of crates.io to Blood

[`pkgs/`](pkgs) holds, among others, ports of top crates from crates.io that neither `std` nor the official `pkg/*` packages of Blood 0.0.23 provide. There are 178 so far. Rust is not needed at run time: it is only used to compare against the original crates.

- [Ranks and selection](#ranks-and-selection)
- [Ported crates](#ported-crates)
- [Crates that Blood already covers](#crates-that-blood-already-covers)
- [Crates not ported yet](#crates-not-ported-yet)
- [Comparing with the original crates](#comparing-with-the-original-crates)
- [Licences](#licences)

Each port is a package of its own. Its README says how to add it to a project, how to use it, and how it differs from the original crate. Every example there runs as a test.

## Ranks and selection

Ranks are by downloads in the last 90 days, as of 2026-12-24 (`sort=recent-downloads` on crates.io). Ranks 1 to 1000 were gone through from the top, then more were added from ranks 1001 to 3000. For data structures the search went on to rank 6000, and a few more were chosen for their kind, whatever their rank.

These were left out:

- Crates whose features `std` or `pkg/*` already has ([list](#crates-that-blood-already-covers))
- Crates for the Rust language or compiler (`syn`, `thiserror`, `pin-project` and others)
- Bridges to an operating system or C library (`libc`, `windows-sys`, `openssl-sys`, `objc2` and others)
- Crates tied to a remote service or a large runtime (`aws-sdk-*`, `tokio`, `wasmparser` and others)

The ports do not copy the original APIs. They follow Blood conventions, with default arguments, `fails`, slices and closures. The module has the name of the package.

## Ported crates

"Speed" is how fast the port is when the original crate is 1: above 1 it is faster, below 1 slower. It is the median of [what was measured](pkgs/README.md#all-ports) for the package, and `just crates-bench --write` fills it in. A dash means that nothing was measured.

| Rank | Crate | Module | Speed | What it does |
| ---: | --- | --- | ---: | --- |
| 19 | [`itertools`](pkgs/itertools) | `itertools` | 1.70 | Adjacent items, combinations, permutations and handling of duplicates |
| 33 | [`smallvec`](pkgs/smallvec) | `smallvec` | 0.80 | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| 34 | [`shlex`](pkgs/shlex) | `shlex` | 1.87 | Splits text into words by the rules of the shell, and quotes words |
| 35 | [`winnow`](pkgs/winnow) | `winnow` | 1.13 | Parsers for a syntax, built by combining small ones |
| 39 | [`heck`](pkgs/heck) | `heck` | 3.20 | Changes the case style of names |
| 97 | [`litemap`](pkgs/litemap) | `litemap` | 0.66 | A map kept as one sorted `Vec` |
| 101 | [`icu_normalizer`](pkgs/normalization) | `normalization` | 1.83 | NFC, NFD, NFKC and NFKD |
| 113 | [`strsim`](pkgs/strsim) | `strsim` | 2.30 | How similar two strings are |
| 123 | [`zerotrie`](pkgs/zerotrie) | `zerotrie` | 1.97 | A map from texts to numbers in a few bytes, read in place |
| 138 | [`tinyvec`](pkgs/smallvec) | `smallvec` | 0.80 | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| 160 | [`nom`](pkgs/winnow) | `winnow` | 1.13 | Parsers for a syntax, built by combining small ones |
| 185 | [`bit-vec`](pkgs/bit_vec) | `bit_vec` | 1.30 | A growing list of bits, with logic on whole lists |
| 230 | [`arrayvec`](pkgs/smallvec) | `smallvec` | 0.80 | An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`) |
| 232 | [`unicode-segmentation`](pkgs/segmentation) | `segmentation` | 1.35 | Word and sentence boundaries |
| 266 | [`unicode-normalization`](pkgs/normalization) | `normalization` | 1.83 | NFC, NFD, NFKC and NFKD |
| 267 | [`encoding_rs`](pkgs/encoding) | `encoding` | 1.55 | Reads and writes the 39 character encodings of the WHATWG standard |
| 279 | [`half`](pkgs/half) | `half` | 1.00 | 16-bit floating point numbers (IEEE 754 binary16 and bfloat16) |
| 307 | [`aes`](pkgs/aes) | `aes` | 0.18 | The AES-128, 192 and 256 block ciphers |
| 314 | [`rand_pcg`](pkgs/rng) | `rng` | 0.99 | Random numbers that give the same sequence for the same seed |
| 317 | [`num-complex`](pkgs/complex) | `complex` | 0.96 | Complex numbers |
| 318 | [`unicode-xid`](pkgs/ucd) | `ucd` | 2.68 | General category, script, and whether a character can be part of an identifier |
| 352 | [`unicode-bidi`](pkgs/bidi) | `bidi` | 1.66 | Reorders lines that mix in text written from right to left |
| 382 | [`rustc-demangle`](pkgs/demangle) | `demangle` | 1.33 | Turns Rust symbol names back into readable form |
| 392 | [`unicode-properties`](pkgs/ucd) | `ucd` | 2.68 | General category, script, and whether a character can be part of an identifier |
| 414 | [`rand_xorshift`](pkgs/rng) | `rng` | 0.99 | Random numbers that give the same sequence for the same seed |
| 417 | [`ctr`](pkgs/cipher) | `cipher` | 0.27 | Modes for block ciphers |
| 429 | [`crc`](pkgs/crc) | `crc` | 4.04 | CRCs from 3 to 64 bits wide |
| 437 | [`stringprep`](pkgs/stringprep) | `stringprep` | 0.94 | Normalizes names and passwords for authentication and XMPP |
| 457 | [`bs58`](pkgs/bs58) | `bs58` | 1.88 | Base58, and Base58Check with its checksum |
| 472 | [`borsh`](pkgs/borsh) | `borsh` | 1.45 | The Borsh of NEAR and Solana |
| 498 | [`bincode`](pkgs/bincode) | `bincode` | 1.04 | The binary data that Rust programs write with serde |
| 501 | [`weezl`](pkgs/lzw) | `lzw` | 1.73 | The LZW compression of GIF and TIFF |
| 531 | [`tinytemplate`](pkgs/tinytemplate) | `tinytemplate` | 1.17 | Small templates with only branches and loops |
| 544 | [`humantime`](pkgs/humantime) | `humantime` | 1.13 | Reads and writes durations such as `1h 30m` |
| 548 | [`cbc`](pkgs/cipher) | `cipher` | 0.27 | Modes for block ciphers |
| 564 | [`markup5ever`](pkgs/html_parser) | `html_parser` | 1.84 | Parses HTML into a tree by the same rules as browsers, and writes it back out |
| 569 | [`html5ever`](pkgs/html_parser) | `html_parser` | 1.84 | Parses HTML into a tree by the same rules as browsers, and writes it back out |
| 588 | [`textwrap`](pkgs/textwrap) | `textwrap` | 1.53 | Wraps paragraphs |
| 596 | [`zopfli`](pkgs/zopfli) | `zopfli` | 1.00 | Takes its time to make Deflate, zlib or gzip data as small as it can |
| 615 | [`approx`](pkgs/approx) | `approx` | 1.22 | Whether two floating point numbers are about equal |
| 648 | [`color_quant`](pkgs/color_quant) | `color_quant` | 1.12 | Reduces the colours of an image to 256 or fewer (NeuQuant) |
| 661 | [`tiff`](pkgs/tiff) | `tiff` | 1.30 | Reads TIFF and BigTIFF images |
| 673 | [`email_address`](pkgs/email) | `email` | 3.24 | Validates email addresses and splits them into parts |
| 697 | [`arraydeque`](pkgs/arraydeque) | `arraydeque` | 0.71 | A queue with a fixed capacity and two ends |
| 699 | [`float-cmp`](pkgs/approx) | `approx` | 1.22 | Whether two floating point numbers are about equal |
| 704 | [`jsonschema`](pkgs/json_schema) | `json_schema` | 0.58 | Checks a JSON value against the rules of a JSON Schema (draft 2020-12) and returns where rules are broken |
| 715 | [`cssparser`](pkgs/css) | `css` | 1.25 | The tokens of CSS, its rules and declarations, and `2n+1` |
| 717 | [`ttf-parser`](pkgs/ttf) | `ttf` | 0.92 | Reads the metrics, names, character map and glyph outlines of TrueType and OpenType fonts |
| 718 | [`cobs`](pkgs/cobs) | `cobs` | 3.22 | Turns bytes into bytes without zeros |
| 724 | [`postcard`](pkgs/bincode) | `bincode` | 1.04 | The binary data that Rust programs write with serde |
| 730 | [`iri-string`](pkgs/iri) | `iri` | 0.94 | Reads the URIs of RFC 3986 and the IRIs of RFC 3987, resolves relative references and normalizes |
| 733 | [`rand_xoshiro`](pkgs/rng) | `rng` | 0.99 | Random numbers that give the same sequence for the same seed |
| 735 | [`fax`](pkgs/fax) | `fax` | 2.68 | Reads and writes the black and white images of fax machines (CCITT Group 3 and Group 4) |
| 751 | [`plist`](pkgs/plist) | `plist` | 1.04 | Reads and writes the settings files of Apple (plist), both as XML and in binary form |
| 791 | [`selectors`](pkgs/selectors) | `selectors` | 1.11 | Finds nodes in a tree with CSS selectors |
| 794 | [`bzip2`](pkgs/bzip2) | `bzip2` | 1.17 | Compresses and decompresses bzip2 |
| 795 | [`termtree`](pkgs/tree) | `tree` | 1.57 | Trees drawn with box characters |
| 799 | [`json-patch`](pkgs/json_patch) | `json_patch` | 1.21 | Makes and applies JSON patches (RFC 6902, and Merge Patch, RFC 7396) |
| 804 | [`rand_distr`](pkgs/distr) | `distr` | 1.13 | Normal, gamma, Poisson and other distributions, and weighted choice |
| 817 | [`jsonptr`](pkgs/json_patch) | `json_patch` | 1.21 | Points at places inside JSON in the form `/a/0/b` (RFC 6901) |
| 833 | [`annotate-snippets`](pkgs/diagnostic) | `diagnostic` | 1.01 | Error reports that point at places in the source text |
| 845 | [`multer`](pkgs/multipart) | `multipart` | 1.67 | Reads multipart/form-data, which browsers use to send files |
| 847 | [`ndarray`](pkgs/ndarray) | `ndarray` | 1.15 | Multi-dimensional arrays |
| 854 | [`cfb`](pkgs/cfb) | `cfb` | 1.63 | Reads and writes compound files (the container of DOC, XLS, MSG and MSI) |
| 857 | [`unicode-linebreak`](pkgs/linebreak) | `linebreak` | 1.88 | Where a line may be broken (UAX #14) |
| 861 | [`salsa20`](pkgs/salsa20) | `salsa20` | 2.72 | Salsa20, XSalsa20 and the secretbox of NaCl |
| 906 | [`unicode-truncate`](pkgs/truncate) | `truncate` | 0.96 | Cuts and pads text by display width |
| 912 | [`http-range-header`](pkgs/http_range) | `http_range` | 0.98 | Reads the `Range` header and turns it into ranges for the size of the file |
| 928 | [`ryu-js`](pkgs/js_number) | `js_number` | 1.54 | Writes numbers the way JavaScript does |
| 929 | [`seahash`](pkgs/seahash) | `seahash` | 1.00 | A fast, non-cryptographic hash |
| 933 | [`cesu8`](pkgs/cesu8) | `cesu8` | 2.87 | CESU-8, and the modified UTF-8 that Java class files and JNI use |
| 938 | [`data-url`](pkgs/data_url) | `data_url` | 13.43 | Reads `data:` URLs by the same rules as browsers (WHATWG) |
| 940 | [`resolv-conf`](pkgs/resolv_conf) | `resolv_conf` | 1.21 | Reads `/etc/resolv.conf`: which name servers to ask, and how |
| 957 | [`smawk`](pkgs/smawk) | `smawk` | 0.89 | Finds where the minimum of each column of a totally monotone matrix is, in linear time |
| 967 | [`sketches-ddsketch`](pkgs/ddsketch) | `ddsketch` | 1.02 | Estimates quantiles in little memory |
| 968 | [`unicode-script`](pkgs/ucd) | `ucd` | 2.68 | General category, script, and whether a character can be part of an identifier |
| 970 | [`version-compare`](pkgs/version) | `version` | 3.80 | Compares version numbers that have no fixed form |
| 988 | [`unit-prefix`](pkgs/unit_prefix) | `unit_prefix` | 1.01 | Prefixes such as `k` and `Mi` |
| 1057 | [`rust-ini`](pkgs/ini) | `ini` | 2.18 | INI files |
| 1058 | [`Inflector`](pkgs/inflector) | `inflector` | 2.47 | English plurals, singulars and ordinals, and the names of tables, classes and foreign keys |
| 1061 | [`rangemap`](pkgs/rangemap) | `rangemap` | 1.00 | Maps and sets keyed by ranges |
| 1065 | [`jsonpath-rust`](pkgs/jsonpath) | `jsonpath` | 6.34 | Picks values, or where they are, out of JSON with JSONPath (RFC 9535) |
| 1086 | [`dlv-list`](pkgs/linked_list) | `linked_list` | 0.91 | A doubly linked list with handles that stay valid |
| 1108 | [`ordered-multimap`](pkgs/ordered_multimap) | `ordered_multimap` | 1.85 | A map with many values for a key that keeps the order of insertion |
| 1148 | [`hdrhistogram`](pkgs/hdr) | `hdr` | 1.20 | A histogram that counts values over a wide range with a fixed number of significant digits |
| 1154 | [`ron`](pkgs/ron) | `ron` | 2.25 | Reads and writes RON, the notation for Rust data, as a tree of named values |
| 1194 | [`ulid`](pkgs/ulid) | `ulid` | 1.25 | 128-bit identifiers that sort by time |
| 1223 | [`blowfish`](pkgs/blowfish) | `blowfish` | 0.99 | Blowfish |
| 1237 | [`y4m`](pkgs/y4m) | `y4m` | 1.13 | Uncompressed video (YUV4MPEG2) |
| 1269 | [`deunicode`](pkgs/deunicode) | `deunicode` | 1.25 | Turns any character into ASCII that reads much the same |
| 1295 | [`bech32`](pkgs/bech32) | `bech32` | 1.96 | Bech32, Bech32m and segwit addresses |
| 1298 | [`rstar`](pkgs/rtree) | `rtree` | 1.24 | An R*-tree |
| 1321 | [`json5`](pkgs/json5) | `json5` | 1.89 | JSON for writing by hand |
| 1339 | [`terminfo`](pkgs/terminfo) | `terminfo` | 2.35 | Reads the table of what a terminal can do (compiled terminfo), and fills in the control strings for moving the cursor, setting colours and so on |
| 1347 | [`ena`](pkgs/union_find) | `union_find` | 1.05 | A disjoint-set structure with a value for each set |
| 1381 | [`shellexpand`](pkgs/shellexpand) | `shellexpand` | 1.02 | Expands `~`, `$NAME` and `${NAME:-default}` |
| 1384 | [`publicsuffix`](pkgs/public_suffix) | `public_suffix` | 1.57 | Where the part of a domain that anyone can register under ends |
| 1416 | [`cassowary`](pkgs/cassowary) | `cassowary` | 2.12 | Solves linear constraints of different strengths |
| 1424 | [`handlebars`](pkgs/handlebars) | `handlebars` | 2.74 | Handlebars templates |
| 1428 | [`caseless`](pkgs/caseless) | `caseless` | 1.12 | Compares while ignoring case, as Unicode defines it |
| 1429 | [`ecb`](pkgs/cipher) | `cipher` | 0.27 | Modes for block ciphers |
| 1431 | [`des`](pkgs/des) | `des` | 1.59 | DES and 3DES |
| 1446 | [`deltae`](pkgs/lab) | `lab` | 0.98 | How different two colours look (CIEDE2000, CIE94, CMC and CIE76), and conversion between L\*a\*b\*, LCh and XYZ |
| 1449 | [`serde_qs`](pkgs/nested_query) | `nested_query` | 1.21 | Converts between nested query strings such as `a[b][]=1` and `std.json.Value` |
| 1465 | [`serde_json_canonicalizer`](pkgs/json_canonical) | `json_canonical` | 4.48 | The canonical form of RFC 8785 |
| 1484 | [`ripemd`](pkgs/ripemd) | `ripemd` | 1.05 | RIPEMD-160 |
| 1534 | [`num-format`](pkgs/num_format) | `num_format` | 1.20 | Digit grouping for 542 locales |
| 1563 | [`ixdtf`](pkgs/iso8601) | `iso8601` | 1.12 | Reads date-times with the annotations of RFC 9557 (time zone, calendar) |
| 1598 | [`quoted_printable`](pkgs/quoted_printable) | `quoted_printable` | 1.69 | An encoding for the bodies of emails |
| 1603 | [`rust-stemmers`](pkgs/stemmer) | `stemmer` | 1.34 | Strips the endings of words so that a search can group them (Snowball) |
| 1669 | [`primal-check`](pkgs/primes) | `primes` | 16.49 | Primality tests for 64-bit integers (never wrong), factorization, and detection of perfect powers |
| 1679 | [`statrs`](pkgs/stats) | `stats` | 1.09 | The density, cumulative probability, quantiles, mean and variance of 22 distributions (normal, gamma, beta, t, F, binomial, Poisson and others), and the gamma, beta and error functions with their inverses |
| 1726 | [`unic-langid`](pkgs/langid) | `langid` | 0.88 | Reads language tags such as `zh-Hant-TW` (BCP 47), writes them in canonical form, matches them, and fills in the missing parts (CLDR 44) |
| 1736 | [`parity-scale-codec`](pkgs/scale) | `scale` | 1.21 | The SCALE of Polkadot |
| 1741 | [`bimap`](pkgs/bimap) | `bimap` | 7.98 | A one-to-one table that can be looked up by the value on either side |
| 1777 | [`ego-tree`](pkgs/ego_tree) | `ego_tree` | 0.91 | A tree whose nodes are named by number, and moved in constant time |
| 1805 | [`daachorse`](pkgs/aho_corasick) | `aho_corasick` | 0.98 | Finds many words in a text in one pass |
| 1841 | [`aes-gcm-siv`](pkgs/gcm_siv) | `gcm_siv` | 0.19 | Authenticated encryption that holds up better when a nonce is reused (RFC 8452) |
| 1877 | [`murmur3`](pkgs/murmur3) | `murmur3` | 1.04 | The 32-bit version of MurmurHash3 and its 128-bit version for x64 |
| 1901 | [`ccm`](pkgs/cipher) | `cipher` | 0.27 | CCM, which also authenticates |
| 1915 | [`rlp`](pkgs/rlp) | `rlp` | 1.36 | The RLP of Ethereum |
| 1948 | [`email-encoding`](pkgs/mail_word) | `mail_word` | 1.07 | Puts Japanese and other non-ASCII text into email headers (RFC 2047) |
| 1961 | [`cmac`](pkgs/cipher) | `cipher` | 0.27 | Authentication codes made with a block cipher |
| 1985 | [`hashbag`](pkgs/hashbag) | `hashbag` | 1.82 | A set that counts how often each item is in it |
| 1993 | [`robust`](pkgs/robust) | `robust` | 1.99 | Decides the orientation of points, and whether a point is inside a circle or sphere, without being misled by rounding errors (Shewchuk's predicates) |
| 2005 | [`fst`](pkgs/fst) | `fst` | 1.19 | Sorted sets and maps in a few bytes, searched by range, by prefix and for near matches |
| 2024 | [`crypto_secretbox`](pkgs/salsa20) | `salsa20` | 2.72 | Salsa20, XSalsa20 and the secretbox of NaCl |
| 2034 | [`bcrypt`](pkgs/blowfish) | `blowfish` | 0.99 | Password hashes |
| 2116 | [`slug`](pkgs/slug) | `slug` | 0.87 | Makes a name for a URL out of a title |
| 2128 | [`pretty`](pkgs/pretty) | `pretty` | 0.72 | A pretty printer that chooses where to break lines to fit a width (Wadler's method) |
| 2156 | [`unsigned-varint`](pkgs/multibase) | `multibase` | 2.04 | Variable-length numbers, 7 bits at a time |
| 2172 | [`string-interner`](pkgs/interner) | `interner` | 1.02 | Gives equal strings the same small number |
| 2188 | [`spdx`](pkgs/spdx) | `spdx` | 1.19 | Reads licence expressions and checks whether the licences you accept are enough |
| 2194 | [`bitpacking`](pkgs/bit_packing) | `bit_packing` | 1.04 | Lists of small or rising numbers in as few bits as they need |
| 2208 | [`iso8601`](pkgs/iso8601) | `iso8601` | 1.12 | Reads ISO 8601 dates (calendar, week and ordinal), times and durations |
| 2210 | [`unicode-security`](pkgs/security) | `security` | 1.26 | Finds identifiers that cannot be told apart by eye (UTS #39) |
| 2211 | [`linkify`](pkgs/linkify) | `linkify` | 1.11 | The ranges of URLs and email addresses in text |
| 2225 | [`maxminddb`](pkgs/maxminddb) | `maxminddb` | 1.18 | Looks up the country or organization of an IP address in `.mmdb` files such as GeoLite2 |
| 2258 | [`rpds`](pkgs/persistent) | `persistent` | 5.38 | Maps and lists where every change gives a new version and the old ones stay |
| 2274 | [`graphql-parser`](pkgs/graphql) | `graphql` | 1.67 | Reads and writes GraphQL queries and schemas |
| 2279 | [`pretty-hex`](pkgs/pretty_hex) | `pretty_hex` | 1.55 | Shows bytes in hexadecimal with addresses and characters |
| 2310 | [`priority-queue`](pkgs/priority_queue) | `priority_queue` | 0.98 | A priority queue whose waiting items can be found by key, given another priority or removed |
| 2350 | [`aes-kw`](pkgs/cipher) | `cipher` | 0.27 | Wraps one key with another (RFC 3394 and 5649) |
| 2353 | [`bson`](pkgs/bson) | `bson` | 1.81 | The documents of MongoDB |
| 2398 | [`http-auth`](pkgs/http_auth) | `http_auth` | 1.45 | Reads `WWW-Authenticate` and makes the answers for Basic and Digest (MD5, SHA-256, `-sess`, `auth-int`, `userhash`) |
| 2418 | [`ropey`](pkgs/rope) | `rope` | 1.54 | A string suited to editing long documents |
| 2420 | [`sfv`](pkgs/structured_fields) | `structured_fields` | 1.22 | The syntax that newer HTTP headers share (RFC 9651) |
| 2440 | [`roff`](pkgs/roff) | `roff` | 5.04 | Builds man pages |
| 2464 | [`wildmatch`](pkgs/wildmatch) | `wildmatch` | 1.44 | Matching with only `*` and `?` |
| 2471 | [`etagere`](pkgs/atlas) | `atlas` | 1.13 | Allocates small rectangles inside a large area, in shelves |
| 2480 | [`grid`](pkgs/grid) | `grid` | 1.22 | A two-dimensional grid that grows by rows and columns, and turns |
| 2519 | [`multihash`](pkgs/multibase) | `multibase` | 2.04 | Hashes prefixed with their kind and length |
| 2562 | [`multibase`](pkgs/multibase) | `multibase` | 2.04 | Encodings whose first character tells the base |
| 2610 | [`sourcemap`](pkgs/sourcemap) | `sourcemap` | 1.68 | Reads and writes source maps, the tables that lead from places in minified JavaScript or CSS to the original |
| 2611 | [`nanoid`](pkgs/nanoid) | `nanoid` | 1.96 | Short random identifiers that are safe in URLs |
| 2653 | [`cityhash-rs`](pkgs/cityhash) | `cityhash` | 0.98 | The 128-bit version of CityHash |
| 2659 | [`bip39`](pkgs/bip39) | `bip39` | 1.63 | Turns random numbers into a list of English words |
| 2726 | [`z85`](pkgs/z85) | `z85` | 1.49 | The Base85 of ZeroMQ |
| 2763 | [`bm25`](pkgs/bm25) | `bm25` | 2.90 | Ranks documents by how well they match the words of a query (Okapi BM25) |
| 2766 | [`natord`](pkgs/natord) | `natord` | 1.63 | Compares the numbers inside names by value |
| 2795 | [`unescaper`](pkgs/unescaper) | `unescaper` | 4.13 | Turns `\n`, `\x41`, `\u{1f600}`, `\101` and the like back into the characters they stand for |
| 2806 | [`base62`](pkgs/multibase) | `multibase` | 2.04 | Writes numbers briefly, with letters and digits only |
| 2834 | [`mailparse`](pkgs/mail) | `mail` | 1.32 | Reads the headers, MIME tree, bodies, dates and address lists of emails |
| 2837 | [`cvss`](pkgs/cvss) | `cvss` | 2.53 | Reads the notation of CVSS 2.0, 3.0, 3.1 and 4.0, the severity of vulnerabilities, and computes the score |
| 2843 | [`cfb-mode`](pkgs/cipher) | `cipher` | 0.27 | Modes for block ciphers |
| 2862 | [`json-strip-comments`](pkgs/json_comments) | `json_comments` | 2.04 | Blanks out comments and trailing commas in the JSON of configuration files |
| 2872 | [`twofish`](pkgs/twofish) | `twofish` | 56.90 | Twofish |
| 2882 | [`totp-rs`](pkgs/otp) | `otp` | 1.39 | The 6-digit codes of authenticator apps (HOTP and TOTP) |
| 2889 | [`ogg`](pkgs/ogg) | `ogg` | 2.88 | The Ogg container |
| 3091 | [`permutation`](pkgs/permutation) | `permutation` | 1.53 | The order that sorts a list, to apply to other lists, undo and combine |
| 3313 | [`sif-itree`](pkgs/interval_tree) | `interval_tree` | 0.81 | Finds which of many intervals overlap a point or a range |
| 3948 | [`yada`](pkgs/double_array) | `double_array` | 1.27 | Finds every key at the start of a text, for the dictionaries of tokenisers |
| 4175 | [`xorf`](pkgs/fuse_filter) | `fuse_filter` | 0.88 | A set that is smaller and quicker than a Bloom filter, and is wrong as seldom |
| 5037 | [`min-max-heap`](pkgs/min_max_heap) | `min_max_heap` | 1.33 | A priority queue that gives both the smallest and the largest |
| 10004 | [`sucds`](pkgs/succinct) | `succinct` | 1.21 | Bits with counting, sorted numbers and wavelet matrices in hardly more room than they need |
| 10056 | [`skiplist`](pkgs/ranked_set) | `ranked_set` | 2.70 | A sorted set that also knows positions |
| 10863 | [`divsufsort`](pkgs/suffix_array) | `suffix_array` | 1.19 | Sorts all endings of a text, to find any piece of it |
| 20000+ | [`ac-library-rs`](pkgs/segment_tree) | `segment_tree` | 0.83 | Sums, minimums and the like over any part of a list that changes |

## Crates that Blood already covers

| Crates | Where in Blood |
| --- | --- |
| `serde`, `serde_json`, `toml`, `csv`, `ciborium`, `rmp`, `quick-xml`, `serde_yaml`, `prost` | `std.json`, `pkg/toml`, `pkg/csv`, `pkg/cbor`, `pkg/msgpack`, `pkg/xml`, `pkg/yaml`, `pkg/proto` |
| `arrow`, `parquet`, `flatbuffers` | `pkg/arrow`, `pkg/parquet`. For FlatBuffers, [`flatbuffers`](pkgs/flatbuffers/flatbuffers.blood) in this repository |
| `flate2`, `zstd`, `brotli`, `lz4_flex`, `xz2`, `snap`, `tar`, `zip` | `std.compress`, `pkg/brotli`, `pkg/lz4`, `pkg/xz`, `pkg/snappy`, `pkg/tar`, `pkg/zip` |
| `sha1`, `sha2`, `sha3`, `md-5`, `blake2`, `blake3`, `hmac`, `hkdf`, `pbkdf2`, `argon2`, `scrypt`, `aes-gcm`, `chacha20poly1305`, `ed25519-dalek`, `x25519-dalek` | `std.crypto`, `std.hash` |
| `siphasher`, `twox-hash`, `crc32fast`, `fnv`, `ahash`, `rapidhash` | `std.hash`, `std.crypto` |
| `base64`, `hex`, `data-encoding`, `percent-encoding`, `url`, `idna`, `uuid`, `mime`, `mime_guess`, `infer` | `std.enc`, `std.url`, `std.uuid`, `std.mime` |
| `regex`, `fancy-regex`, `aho-corasick`, `memchr`, `bstr`, `unicode-width` | `pkg/regex`, `std.bytes`, `std.text`, `std.unicode` |
| `indexmap`, `linked-hash-map`, `bitflags`, `fixedbitset`, `bit-set`, `slab`, `slotmap`, `generational-arena`, `id-arena`, `typed-arena`, `bumpalo`, `dary_heap` | `std.map`, `std.bit`, `std.slot_map`, `std.arena`, `std.BinaryHeap` (each node has four children) |
| `petgraph`, `topological-sort`, `lru`, `quick_cache`, `moka`, `roaring`, `fastbloom`, `hyperloglogplus`, `radix_trie`, `prefix-trie`, `ip_network_table` | `pkg/graph`, `pkg/cache`, `pkg/bitmap`, `pkg/sketch`, `pkg/trie` |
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

`phf` builds tables while compiling. In Blood, a `const` `Map` does that:

```blood
const UNITS: Map<str, u64> = {
    let m = Map.new<str, u64>()
    m.insert("KiB", 1024)
    m.insert("MiB", 1048576)
    m
}
UNITS.get("KiB")? // => 1024
```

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
| 3435 | `fsst` | Compressing many short texts, each of which can be read alone |
| 4455, 4457 | `louds-rs`, `trie-rs` | Tries in about two bits for each node |

## Comparing with the original crates

```sh
just crates-test                     # Blood tests, the examples in the READMEs, and the comparison
python3 tests/crates/check.py html   # compare only the ones you pick
just crates-bench                    # compare the speed
python3 bench/crates.py --check 1000 # compare the data structures on random input
just crates-tables                   # regenerate the *_data.blood files
```

[A Python script](tests/crates/check.py) generates the inputs and gives the same ones to [a program that calls the original crates](tests/crates/src/main.rs) and [a program that calls the Blood versions](tests/crates/oracle.blood), then compares the outputs. There are about 1.37 million inputs. The random seed is fixed, so the inputs are always the same. Rust and Python 3 are required.

About 40,000 of the outputs are not byte-for-byte equal but count as a match. Floating point results may differ in the last few digits. Where the original crate has a mistake or departs from the specification, the port follows the specification and its README says so under "Differences". Those parts are either left out of the comparison, or compared after correcting the output of the original.

Sixteen of the data structures are compared in another way. `python3 bench/crates.py --check 1000` makes 1,000 random lists of operations for each of them, gives them to the crate and to the port in one process, and shows the shortest list it can find for which they differ. Where the crate has a format, the bytes must be the same too.

[Speed of the ports against the original crates](bench/CRATES.md) compares the time of all 154 packages, with the same outputs.

Tables such as character properties and encodings are in the `*_data.blood` files. They are generated from [crates with pinned versions](tests/crates/Cargo.toml) and are not edited by hand.

## Licences

A port is under the MIT licence if the original can be used under it or sets no conditions. Each package has a `LICENSE` with the copyright notices of the original. [The list of the originals](licenses/crates.md) has all of them.

These have other terms:

| Packages | Licence |
| --- | --- |
| [`ddsketch`](pkgs/ddsketch), [`js_number`](pkgs/js_number), [`json_comments`](pkgs/json_comments), [`linebreak`](pkgs/linebreak), [`scale`](pkgs/scale), [`spdx`](pkgs/spdx), [`zopfli`](pkgs/zopfli) | Apache-2.0 |
| [`inflector`](pkgs/inflector) | BSD-2-Clause |
| [`deunicode`](pkgs/deunicode), [`ogg`](pkgs/ogg), [`sourcemap`](pkgs/sourcemap) | BSD-3-Clause |
| [`ego_tree`](pkgs/ego_tree), [`maxminddb`](pkgs/maxminddb) | ISC |
| [`approx`](pkgs/approx) | MIT and Apache-2.0 |
| [`encoding`](pkgs/encoding) | MIT and BSD-3-Clause |
| [`iso8601`](pkgs/iso8601), [`litemap`](pkgs/litemap), [`normalization`](pkgs/normalization), [`ucd`](pkgs/ucd), [`zerotrie`](pkgs/zerotrie) | MIT and Unicode-3.0 |
| [`css`](pkgs/css), [`priority_queue`](pkgs/priority_queue), [`selectors`](pkgs/selectors) | MPL-2.0 |
