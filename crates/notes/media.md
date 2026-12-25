# Image, audio and document files

### y4m

`playground.y4m` · #1237 · Uncompressed video (YUV4MPEG2). Reads and writes one frame at a time.

```blood
let r = playground.y4m.read("YUV4MPEG2 W2 H2 F25:1 C420jpeg\nFRAME\nabcdef")?
"${r.header.width}x${r.header.height}" // => "2x2"
let .Some(frame) = r.next()? else { assert false; return }
std.bytes.to_str(frame.y)? // => "abcd"
```

Differences: Also reads depths of 9, 14 and 16 bits, and greyscale of 9 bits or more. Unknown fields are kept even if they do not start with `X`. A file cut off before a frame header is told apart from the end.

### ogg

`playground.ogg` · #2889 · The Ogg container. Takes out and writes the packets of Opus, Vorbis and others.

```blood
let w = playground.ogg.Writer.new()
w.push(7, b"OpusHead", 0, .Page)
w.push(7, b"sound", 960, .Stream)
let r = playground.ogg.Reader.new(w.finish())
let .Some(head) = r.next()? else { assert false; return }
std.bytes.to_str(head.data)? // => "OpusHead"
```

Differences: Only the last packet that ends in a page has a `position`. A file cut off inside a page header is an error (the crate ends silently). `finish` also writes what is left of streams that were not marked as ended (the crate loses it).

### cvss

`playground.cvss` · #2837 · Reads the notation of CVSS 2.0, 3.0, 3.1 and 4.0, the severity of vulnerabilities, and computes the score.

```blood
let flaw = playground.cvss.parse("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:H/I:H/A:H/E:P")?
flaw.base() // => 9.6
flaw.score() // => 9.1
flaw.severity() // => .Critical
flaw.get("UI") // => .Some("R")
```

Differences: A missing base metric is an error in version 3 too. Lowercase values are not accepted. `score` uses all the metrics given (for versions 2 and 3 the crate gives only the base score).

### spdx

`playground.spdx` · #2188 · Reads licence expressions and checks whether the licences you accept are enough. Names and properties can be looked up in the list too.

```blood
let e = playground.spdx.parse("MIT OR (Apache-2.0 WITH LLVM-exception AND BSD-3-Clause)")?
e.allows([playground.spdx.term("MIT")?]) // => true
"${playground.spdx.parse("Apache 2.0/GPL-2.0+", true)?}" // => "Apache-2.0 OR GPL-2.0-or-later"
let .Some(isc) = playground.spdx.license("isc") else { assert false; return }
isc.name // => "ISC License"
```

Differences: Upper and lower case in names are the same (as in the standard). An empty name after `LicenseRef-` is an error. `GNU GPL v2` in lenient reading is GPL-2.0 (GPL-3.0 in the crate). There are no licence texts, and no detection from a text.

### maxminddb

`playground.maxminddb` · #2225 · Looks up the country or organization of an IP address in `.mmdb` files such as GeoLite2. It can list the networks too.

```blood
// Usually the contents of an .mmdb file. This is a tiny one that says 128.0.0.0/1 is Japan.
let file = b"\x00\x00\x01\x00\x00\x11\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xe1\x48iso_code\x42JP\xab\xcd\xefMaxMind.com".to_vec()
file.push_bytes(b"\xe4\x4anode_count\xa1\x01\x4brecord_size\xa1\x18\x4aip_version\xa1\x04\x5bbinary_format_major_version\xa1\x02")
let found = playground.maxminddb.read(file)?.lookup(std.sys.IpAddr.parse("200.1.2.3")?)?
"${found.address.text()}/${found.prefix}" // => "128.0.0.0/1"
let .Some(place) = found.value else { assert false; return }
(place.get("iso_code") is .Some(.Text("JP"))) // => true
```

Differences: Values are returned as `Value`, without a type chosen beforehand. There is no check of the file (`verify`).

### terminfo

`playground.terminfo` · #1339 · Reads the table of what a terminal can do (compiled terminfo), and fills in the control strings for moving the cursor, setting colours and so on.

```blood
// setaf chooses between 8, 16 and 256 colours by the number.
let setaf = "\x1b[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m"
std.bytes.to_str(playground.terminfo.expand(setaf, [.Number(12)])?)? // => "\x1b[94m"
let missing = (try playground.terminfo.parse(b"not an entry")) is .Err(.Magic) // => true
```

Differences: Capabilities are looked up by their short names, such as `colors` and `cup`. Formatting is the same as in ncurses (in the crate `%!` is inverted, nested conditionals go wrong, `%3d` pads with zeros, and an unknown command loops forever). Broken offsets are an error, not a panic. There is no searching through environment variables and the disk, and no reading of the source form for `tic`.

### iso8601

`playground.iso8601` · #2208 · Reads ISO 8601 dates (calendar, week and ordinal), times and durations. Dates are returned as `std.time.Date`.

```blood
playground.iso8601.parse("2024-W01-1")?.date == playground.iso8601.parse("20240101")?.date // => true
let d = playground.iso8601.parse_duration("P1DT1.5H")?
(d.days, d.hours, d.minutes) // => (1, 1, 30)
let twice = playground.iso8601.Duration { days: 2 * d.days, ..d }
twice.text() // => "P2DT1H30M"
```

Differences: Week and ordinal dates are checked against the calendar and become ordinary dates. Errors: anything left over at the end, a date with only some of its separators, hour 24, and a time with a fraction on a unit above seconds. There are no durations in the form `P0003-06-04T12:30:05`.

### ixdtf

`playground.iso8601` · #1563 · Reads date-times with the annotations of RFC 9557 (time zone, calendar). In the same module as iso8601.

```blood
let m = playground.iso8601.parse("2024-05-01T10:00+09:00[Asia/Tokyo][u-ca=japanese]")?
m.zone // => .Some(playground.iso8601.Zone { name: "Asia/Tokyo", critical: false })
m.calendar // => .Some("japanese")
m.timestamp().map({ move t => std.time.format_rfc3339(t) }) // => .Some("2024-05-01T01:00:00Z")
```

Differences: Unknown annotations go into `tags`, and are an error if marked with `!` (they cannot be handled by a function of your own as in the crate). `parse_time` takes even `1030`, which could also be a month and day, as a time. There are no forms with only a year and month or only a month and day. UTF-16 input is not supported.

### sourcemap

`playground.sourcemap` · #2610 · Reads and writes source maps, the tables that lead from places in minified JavaScript or CSS to the original.

```blood
let m = playground.sourcemap.parse("{\"version\":3,\"sources\":[\"a.ts\"],\"names\":[\"add\"],\"mappings\":\"AAAA,GAAGA\"}")?
let found = m.lookup(0, 5) ?? fail std.NotFound {}
(found.column, found.origin) // => (3, .Some(playground.sourcemap.Origin { source: 0, line: 0, column: 3, name: .Some(0) }))
m.names[0] // => "add"
playground.sourcemap.find_url("f()\n//# sourceMappingURL=out.js.map") // => .Some("out.js.map")
```

Differences: A map divided into `sections` is merged into one when read. A `null` source is `.None`, not an empty name. A version other than 3, characters outside Base64, negative positions and numbers that do not fit in 32 bits are errors. There are no `rangeMappings`, no `debugId`, no extensions for Hermes and RAM bundles, no composing of two maps and no guessing of the original function names.

### tiff

`playground.tiff` · #661 · Reads TIFF and BigTIFF images. The table of values is read by `playground.ifd`.

```blood
let data = std.enc.base64_decode_vec(b"SUkqAAgAAAAHAAABAwABAAAAAgAAAAEBAwABAAAAAQAAAAIBAwABAAAACAAAAAYBAwABAAAAAgAAABEBAwABAAAAYgAAABUBAwABAAAAAwAAABcBAwABAAAABgAAAAAAAAAHAAAAAAk=", .Standard)?
let file = playground.tiff.read(move data)?
file.value(0, 259)? // => .None
let image = file.image(0, 1000)?
(image.width, image.color, image.bits) // => (2, .Rgb, 8)
image.samples // => [7, 0, 0, 0, 0, 9]
```

Differences: Pixels of less than 8 bits, which the crate returns packed, and colours stored in planes come out as one number per sample, pixel by pixel. Palette images are turned into colours too (the crate refuses them). It reads integers of up to 16 bits in greyscale, RGB, palette and CMYK, compressed with PackBits, LZW, Deflate or CCITT Group 4. There is no JPEG, ZSTD or WebP compression, no floating point, no YCbCr or Lab, and no writing. If a tag appears twice, the first one counts, not the last.

### zopfli

`playground.zopfli` · #596 · Takes its time to make Deflate, zlib or gzip data as small as it can.

```blood
let options = playground.zopfli.Options {}
let text = std.text.repeat("round and round it goes, ", 40)
let packed = playground.zopfli.deflate(text, options)
packed.len() // => 30
std.compress.deflate.inflate_raw(packed, 1000)?.len() // => 1000
```

Differences: The output is the same as that of the crate, to the byte. The search for matches is done once per block and reused. There is no writing bit by bit: all goes in and all comes out. Nor is there a setting to force a single block type (`BlockType`).

### fax

`playground.fax` · #735 · Reads and writes the black and white images of fax machines (CCITT Group 3 and Group 4).

```blood
let pixels: [u8] = [0b00011000, 0b00111100, 0b00111100, 0b00011000]
let packed = playground.fax.encode_g4(pixels, 8)
std.text.to_hex(packed) // => "31d3f6a0020020"
playground.fax.decode_g4(packed, 8, 100)? == pixels // => true
```

Differences: Takes and returns images packed at one bit per pixel, instead of the positions in each row where the colour changes. A row that does not fit the width, and an end mark in the middle of a row, are errors. It does not make a TIFF around Group 4 data (`playground.tiff` reads those). Group 3 is one-dimensional rows only, as in the crate, and read only.

### cfb

`playground.cfb` · #854 · Reads and writes compound files (the container of DOC, XLS, MSG and MSI).

```blood
let w = playground.cfb.Writer.new()
w.add_stream("Data/short", b"hello".to_vec())?
let f = playground.cfb.read(w.finish(false))?
f.stream("/data/SHORT")? // => b"hello".to_vec()
f.entries.len() // => 3
```

Differences: Takes and makes whole files. An open file cannot be changed in part, and nothing can be deleted. Faults that do no harm to reading (the order of siblings, colours and so on) are let through, and there is no strict check like `open_strict` in the crate. Storages can be up to 100 deep.

### ttf-parser

`playground.ttf` · #717 · Reads the metrics, names, character map and glyph outlines of TrueType and OpenType fonts.

```blood
let packed = std.enc.base64_decode_vec(b"Y2BkYGBgZwCD5NzEAgiLoQaIpdJzKtOg/GlAbJORmpgC5V8CYrMMoACEy8gBJFQycksqoHwdIMGRk58MkzcB8XMTK6DmM9oACTYQg4GZAeQCHiCPD0g7MjAB+UxgMQhgYmAwNDY9kcLw/z9cjIuBIYVBAVlECaQOiJkYsAAWBuIAM35pRrDhrODQ4mIQZpBjYAgAagIA", .Standard)?
let font = playground.ttf.read(std.compress.deflate.inflate_raw(packed, 1000)?, 0)?
let glyph = font.glyph('A') ?? 0
font.advance(glyph)? // => 512
font.outline(glyph)?[1] // => playground.outline.Segment.Line { x: 200.0, y: 0.0 }
```

Differences: It reads cmap, glyf, CFF, kern, name and the metrics tables. Variable fonts are read in their default form, and CFF2 is not read. There is no GSUB or GPOS, and there are no colour or bitmap glyphs, glyph names or vertical metrics. The outline of a blank glyph is empty, not an error. Broken tables are used as far as they can be read. A glyph that swells by using its parts over and over ends in an error. All glyphs of 114 fonts at hand (TrueType and CFF, up to 50,000 glyphs) gave the same outlines as the crate. The outline type is in `playground.outline`, and `playground.cff` reads just the CFF table.
