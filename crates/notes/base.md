# Strings, iteration, numbers and random numbers

### itertools

`playground.itertools` · #19 · Adjacent items, combinations, permutations and handling of duplicates.

```blood
let xs: Vec<u64> = [1, 2, 3]
let sums: Vec<u64> = []
playground.itertools.each_combination(xs, 2) { c => sums.push(c[0] + c[1]) }
sums // => [3, 4, 5]
playground.itertools.unique([3u64, 1, 3, 2, 1]) // => [3, 1, 2]
playground.itertools.run_lengths([7u64, 7, 9]) // => [(2, 7), (1, 9)]
```

Differences: Works on slices and closures instead of iterators. The closure borrows one buffer that is reused, so nothing is allocated per combination.

### winnow

`playground.winnow` · #35, nom #160 · Parsers for a syntax, built by combining small ones.

```blood
priv fn list(mut i: playground.winnow.Input) -> Vec<u64> fails { playground.winnow.Miss } {
    playground.winnow.literal(mut i, "[")?
    let out = playground.winnow.separated(mut i, 0, { mut i => try playground.winnow.uint(mut i) }, { mut i => try playground.winnow.literal(mut i, ",") })?
    playground.winnow.literal(mut i, "]")?
    out
}
playground.winnow.parse("[1,20,3]", { mut i => try list(mut i) })? // => [1, 20, 3]
let missed = match try playground.winnow.parse("[1 2]", { mut i => try list(mut i) }) { .Ok(_) => "", .Err(e) => e.describe("[1 2]") }
missed // => "line 1, column 3: expected `]`"
```

Differences: A failure is reported for the alternative that got furthest (winnow reports the last one). Partial input is not supported.

### smallvec

`playground.smallvec` · #33, tinyvec #138, arrayvec #230 · An array that does not touch the heap while it is small (`SmallVec`), and an array with a fixed capacity (`ArrayVec`).

```blood
let v = playground.smallvec.SmallVec.new<u64, [u64; 4]>()
for i in 0..4 { v.push(i) }
v.spilled() // => false
v.push(4)
v.spilled() // => true
v.view_of()[4] // => 4
```

Differences: The capacity is one of 2, 4, 8, 16 and 32. Once emptied, the array goes back from the heap to its inline storage.

### shlex

`playground.shlex` · #34 · Splits text into words by the rules of the shell, and quotes words.

```blood
playground.shlex.split("cp 'my file' b\\ c # note")? // => ["cp", "my file", "b c"]
playground.shlex.join(["echo", "it's"])? // => "echo \"it's\""
```

Differences: A `\` followed by a newline at the start of a word leaves nothing behind, as in the shell (the crate makes an empty word). Errors carry the line number.

### heck

`heck` · #39 · Changes the case style of names. This one is [a package of its own](../heck).

```blood
heck.snake_case("XMLHttpRequest") // => "xml_http_request"
heck.upper_camel_case("xml http-request") // => "XmlHttpRequest"
```

Differences: Letters whose upper or lower case has no counterpart can come out differently because the Unicode versions differ.

### unicode-normalization

`playground.normalization` · #266, icu_normalizer #101 · NFC, NFD, NFKC and NFKD.

```blood
playground.normalization.nfc("e\u{301}") // => "é"
playground.normalization.nfkc("ﾊﾟ①") // => "パ1"
```

Differences: The tables are Unicode 18 (the crates have 16 or 17). Only characters added in the newer versions give different results.

### strsim

`playground.strsim` · #113 · How similar two strings are.

```blood
playground.strsim.levenshtein("kitten", "sitting") // => 3
playground.strsim.osa_distance("ab", "ba") // => 1
playground.strsim.jaro_winkler("cheeseburger", "cheese fries") > 0.86 // => true
```

Differences: `sorensen_dice` counts pairs of adjacent characters, not of adjacent bytes.

### phf

A standard `const` `Map` is enough · #146 · Tables built at compile time.

```blood
const UNITS: Map<str, u64> = {
    let m = Map.new<str, u64>()
    m.insert("KiB", 1024)
    m.insert("MiB", 1048576)
    m
}
UNITS.get("KiB")? // => 1024
```

### unicode-segmentation

`playground.segmentation` · #232 · Word and sentence boundaries. The standard library already has graphemes.

```blood
playground.segmentation.words("Can't stop, won't.") // => ["Can't", "stop", "won't"]
playground.segmentation.split_sentences("Hi. It is 3.5 km.") // => ["Hi. ", "It is 3.5 km."]
```

### encoding_rs

`playground.encoding` · #267 · Reads and writes the 39 character encodings of the WHATWG standard.

```blood
let sjis = playground.encoding.for_label("shift_jis") ?? .Utf8
let bytes = playground.encoding.encode("日本", sjis).bytes
bytes // => [0x93u8, 0xFA, 0x96, 0x7B]
playground.encoding.decode(bytes, sjis).text // => "日本"
```

Differences: The whole text is passed at once. There is no API for passing it in pieces.

### half

`playground.half` · #279 · 16-bit floating point numbers (IEEE 754 binary16 and bfloat16).

```blood
playground.half.F16.from_f32(0.1).to_f64() // => 0.0999755859375
```

Differences: Converting `f64` to `bf16` rounds correctly in one step (the crate rounds twice, so the last digit can be off).

### num-complex

`playground.complex` · #317 · Complex numbers.

```blood
let z = playground.complex.parse("3+4i")?
z.norm() // => 5.0
"${z.mul(z)}" // => "-7.0+24.0i"
```

Differences: `f64` only. At the ends of the range, `acosh` and `atanh` return infinity where the crate gives NaN.

### unicode-xid

`playground.ucd` · #318, unicode-properties #392, unicode-script #968 · General category, script, and whether a character can be part of an identifier.

```blood
playground.ucd.category('あ').code() // => "Lo"
playground.ucd.script('あ').name() // => "Hiragana"
playground.ucd.is_xid_start('_') // => false
```

### unicode-bidi

`playground.bidi` · #352 · Reorders lines that mix in text written from right to left.

```blood
let text = "abc אבג 123"
playground.bidi.analyze(text, .None).reorder_line(text, 0, text.len()) // => "abc 123 גבא"
```

Differences: Whitespace at the end of a line goes back to the direction of the paragraph (rule L1 of UAX #9).

### crc

`playground.crc` · #429 · CRCs from 3 to 64 bits wide. Pick one by its catalogue name or by its polynomial.

```blood
playground.crc.Crc.named("CRC-16/ARC").checksum(b"123456789") // => 0xBB3D
```

### stringprep

`playground.stringprep` · #437 · Normalizes names and passwords for authentication and XMPP.

```blood
playground.stringprep.saslprep("I\u{ad}X")? // => "IX"
```

### bs58

`playground.bs58` · #457 · Base58, and Base58Check with its checksum.

```blood
playground.bs58.encode(b"Hello World!") // => "2NEpo7TZRRrLZSi2U"
playground.bs58.decode(playground.bs58.encode(b"abc"))? // => b"abc"
```

### weezl

`playground.lzw` · #501 · The LZW compression of GIF and TIFF.

```blood
let packed = playground.lzw.encode(b"aaaaaaaaaa", playground.lzw.TIFF)?
playground.lzw.decode(packed, playground.lzw.TIFF, 100)? // => b"aaaaaaaaaa"
```

Differences: The crate drops the 17th branch when compressing, so its output is slightly longer. Each side can read the other's output.

### humantime

`playground.humantime` · #544 · Reads and writes durations such as `1h 30m`.

```blood
playground.humantime.parse("1h 30m")?.ns // => 5400000000000
playground.humantime.format(std.time.seconds(90061)) // => "1day 1h 1m 1s"
```

Differences: Fractional durations are computed exactly. The limit is about 292 years, what an `i64` of nanoseconds can hold.

### textwrap

`playground.textwrap` · #588 · Wraps paragraphs.

```blood
let options = playground.textwrap.Options.new(10)
playground.textwrap.wrap("To be, or not to be: that is the question", options) // => ["To be,", "or not to", "be: that", "is the", "question"]
playground.textwrap.dedent("  a\n    b\n") // => "a\n  b\n"
```

Differences: Width is counted per grapheme. Line break positions follow the newer Unicode version. There are no custom word separators and no hyphenation from dictionaries.

### approx

`playground.approx` · #615, float-cmp #699 · Whether two floating point numbers are about equal.

```blood
playground.approx.near(0.1 + 0.2, 0.3, playground.approx.F64) // => true
playground.approx.near(1.0, 1.001, playground.approx.F64) // => false
playground.approx.steps(1.0, 1.0000000000000002) // => 1
```

### color_quant

`playground.color_quant` · #648 · Reduces the colours of an image to 256 or fewer (NeuQuant).

```blood
let pixels: Vec<u8> = []
for i in 0..4096 { for c in (if i % 2 == 0 { [250u8, 10, 10, 255] } else { [10u8, 10, 250, 255] }) { pixels.push(c) } }
let palette = playground.color_quant.Palette.learn(pixels, 64, 1)
let index = palette.indices(pixels)
index[0] == index[2] && index[0] != index[1] // => true
```

Differences: The search always picks the nearest colour (the crate stops early based on green, and can pick one slightly further away).

### email_address

`playground.email` · #673 · Validates email addresses and splits them into parts.

```blood
let a = playground.email.parse("\"a b\"@Example.com")?
a.domain() // => "example.com"
playground.email.parse_mailbox("Alice <alice@example.com>")?.0 // => "Alice"
```

Differences: The domain is lowercased. `uri` escapes characters as RFC 6068 says.

### cobs

`playground.cobs` · #718 · Turns bytes into bytes without zeros. Used to delimit packets on a serial line.

```blood
playground.cobs.encode([1u8, 0, 2]) // => [2u8, 1, 2, 2]
```

### rand_pcg

`playground.rng` · #314, rand_xorshift #414, rand_xoshiro #733 · Random numbers that give the same sequence for the same seed. The values are the same as in Rust.

```blood
let r = playground.rng.Pcg32.new(42, 54)
r.next_u32() // => 0xA15C02B7
```

### bzip2

`playground.bzip2` · #794 · Compresses and decompresses bzip2. The compressed output is the same as that of libbzip2, byte for byte.

```blood
let packed = playground.bzip2.compress(b"hello hello hello", 9)
playground.bzip2.decompress(packed, 1000)? // => b"hello hello hello"
```

Differences: The randomized blocks of the 1990s are not read. Extra data at the end is an error.

### rand_distr

`playground.distr` · #804 · Normal, gamma, Poisson and other distributions, and weighted choice.

```blood
let r = playground.rng.Pcg64Mcg.seeded(1)
let x = playground.distr.normal(mut r, 0.0, 1.0)
x.abs() < 10.0 // => true
let dice = playground.distr.Weighted.new([0.0, 1.0])
dice.pick(mut r) // => 1
```

### ndarray

`playground.ndarray` · #847 · Multi-dimensional arrays. Slicing and transposing do not copy.

```blood
let a = playground.ndarray.Array.from_fn([2, 3]) { at => at[0] * 10 + at[1] }
a.view().transpose().at([2, 1]) // => 12
a.view().slice(1, 0, 3, 2).to_array().elements() // => [0, 2, 10, 12]
```

Differences: At most 6 axes. The matrix product is for `f64` only. In Blood 0.0.22 a function cannot return a view that it made itself.

### unicode-linebreak

`playground.linebreak` · #857 · Where a line may be broken (UAX #14).

```blood
[b.at for b in playground.linebreak.linebreaks("a b\n今日")] // => [2, 4, 7, 10]
```

Differences: Thai, Lao, Khmer and Burmese are not broken inside words, because there is no dictionary.

### unicode-truncate

`playground.truncate` · #906 · Cuts and pads text by display width.

```blood
playground.truncate.start("日本語", 5) // => "日本"
playground.truncate.fit("ab", 5, .Right) // => "   ab"
```

Differences: Inputs that make the crate panic when cutting out the middle work here.

### ryu-js

`playground.js_number` · #928 · Writes numbers the way JavaScript does.

```blood
playground.js_number.to_str(1e21) // => "1e+21"
playground.js_number.to_fixed(1.005, 2) // => "1.00"
```

### seahash

`playground.seahash` · #929 · A fast, non-cryptographic hash.

```blood
playground.seahash.hash(b"to be or not to be") // => 1988685042348123509
```

### smawk

`playground.smawk` · #957 · Finds where the minimum of each column of a totally monotone matrix is, in linear time.

```blood
playground.smawk.row_minima(3, 3, { (i: u64, j: u64) -> u64 => if i > j { i - j } else { j - i } }) // => [0, 1, 2]
```

### sketches-ddsketch

`playground.ddsketch` · #967 · Estimates quantiles in little memory. The error is relative to the value.

```blood
let s = playground.ddsketch.Sketch.default()
for i in 1..1001 { s.add(i.to_f64()) }
let p99 = s.quantile(0.99) ?? 0.0
(p99 - 990.0).abs() < 10.0 // => true
```

Differences: Decoding refuses data with broken counts or indexes.

### unit-prefix

`playground.unit_prefix` · #988 · Prefixes such as `k` and `Mi`.

```blood
let s = playground.unit_prefix.binary(1536.0)
s.symbol() // => "Ki"
```
