# 画像・音声・文書のファイル

### y4m

`playground.y4m` · #1237 · 圧縮しない動画(YUV4MPEG2)。フレームを 1 枚ずつ読み書きする。

```blood
let r = playground.y4m.read("YUV4MPEG2 W2 H2 F25:1 C420jpeg\nFRAME\nabcdef")?
"${r.header.width}x${r.header.height}" // => "2x2"
let .Some(frame) = r.next()? else { assert false; return }
std.bytes.to_str(frame.y)? // => "abcd"
```

違い: 9・14・16 ビットの深さと白黒の 9 ビット以上も読む。知らない欄は `X` で始まらないものも残す。フレームの見出しの手前で切れたファイルを、終わりと区別する。

### ogg

`playground.ogg` · #2889 · Ogg の入れ物。Opus や Vorbis のパケットを取り出し、書き込む。

```blood
let w = playground.ogg.Writer.new()
w.push(7, b"OpusHead", 0, .Page)
w.push(7, b"sound", 960, .Stream)
let r = playground.ogg.Reader.new(w.finish())
let .Some(head) = r.next()? else { assert false; return }
std.bytes.to_str(head.data)? // => "OpusHead"
```

違い: 位置(`position`)は、ページの中で最後に終わるパケットにだけ付く。ページの見出しの途中で切れたら誤り(実物は黙って終わる)。`finish` は、終わりを告げていない流れの残りも書き出す(実物は失う)。

### cvss

`playground.cvss` · #2837 · 脆弱性の深刻さ CVSS 2.0・3.0・3.1・4.0 の記法を読み、点数を出す。

```blood
let flaw = playground.cvss.parse("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:H/I:H/A:H/E:P")?
flaw.base() // => 9.6
flaw.score() // => 9.1
flaw.severity() // => .Critical
flaw.get("UI") // => .Some("R")
```

違い: 第 3 版でも、基本の指標が欠けていれば誤り。値の小文字は受け付けない。`score` は与えられた指標をすべて使う(実物の第 2・3 版は基本の点だけ)。

### spdx

`playground.spdx` · #2188 · ライセンスの式を読み、手持ちの許可で足りるかを調べる。一覧の名前と性質も引ける。

```blood
let e = playground.spdx.parse("MIT OR (Apache-2.0 WITH LLVM-exception AND BSD-3-Clause)")?
e.allows([playground.spdx.term("MIT")?]) // => true
"${playground.spdx.parse("Apache 2.0/GPL-2.0+", true)?}" // => "Apache-2.0 OR GPL-2.0-or-later"
let .Some(isc) = playground.spdx.license("isc") else { assert false; return }
isc.name // => "ISC License"
```

違い: 名前の大文字と小文字を区別しない(規格どおり)。`LicenseRef-` の後が空なら誤り。緩い読み方の `GNU GPL v2` は GPL-2.0(実物は GPL-3.0)。ライセンスの本文と、本文からの判定はない。

### maxminddb

`playground.maxminddb` · #2225 · GeoLite2 などの `.mmdb` から、IP アドレスの国や組織を引く。ネットワークの一覧も取れる。

```blood
// 普通は .mmdb ファイルの中身。ここでは 128.0.0.0/1 が日本という、小さなもの。
let file = b"\x00\x00\x01\x00\x00\x11\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xe1\x48iso_code\x42JP\xab\xcd\xefMaxMind.com".to_vec()
file.push_bytes(b"\xe4\x4anode_count\xa1\x01\x4brecord_size\xa1\x18\x4aip_version\xa1\x04\x5bbinary_format_major_version\xa1\x02")
let found = playground.maxminddb.read(file)?.lookup(std.sys.IpAddr.parse("200.1.2.3")?)?
"${found.address.text()}/${found.prefix}" // => "128.0.0.0/1"
let .Some(place) = found.value else { assert false; return }
(place.get("iso_code") is .Some(.Text("JP"))) // => true
```

違い: 値は型を決めずに `Value` として返す。ファイルの検査(`verify`)はない。

### terminfo

`playground.terminfo` · #1339 · 端末ごとの能力の表(コンパイル済みの terminfo)を読み、カーソル移動や色の制御文字列に値を入れる。

```blood
// setaf は、8 色・16 色・256 色を番号で使い分ける。
let setaf = "\x1b[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m"
std.bytes.to_str(playground.terminfo.expand(setaf, [.Number(12)])?)? // => "\x1b[94m"
let missing = (try playground.terminfo.parse(b"not an entry")) is .Err(.Magic) // => true
```

違い: 能力は `colors` や `cup` のような短い名前で引く。書式は ncurses と同じ(実物は `%!` が逆、選択の入れ子が誤り、`%3d` を 0 で埋める、知らない命令で無限に回る)。壊れた位置の指定は panic ではなく誤り。環境変数やディスクからの探索と、`tic` の元になる書き方の読み取りはない。

### iso8601

`playground.iso8601` · #2208 · ISO 8601 の日付(暦・週・通し番号)、時刻、期間を読む。日付は `std.time.Date` で返る。

```blood
playground.iso8601.parse("2024-W01-1")?.date == playground.iso8601.parse("20240101")?.date // => true
let d = playground.iso8601.parse_duration("P1DT1.5H")?
(d.days, d.hours, d.minutes) // => (1, 1, 30)
let twice = playground.iso8601.Duration { days: 2 * d.days, ..d }
twice.text() // => "P2DT1H30M"
```

違い: 週と通し番号の日付は、暦にあるかを確かめて普通の日付にする。後ろに余りがある入力、区切りを一部だけ省いた日付、24 時、秒より上の単位に付いた小数の時刻は誤り。`P0003-06-04T12:30:05` の形の期間はない。

### ixdtf

`playground.iso8601` · #1563 · RFC 9557 の注記(時間帯や暦)が付いた日時を読む。iso8601 と同じモジュール。

```blood
let m = playground.iso8601.parse("2024-05-01T10:00+09:00[Asia/Tokyo][u-ca=japanese]")?
m.zone // => .Some(playground.iso8601.Zone { name: "Asia/Tokyo", critical: false })
m.calendar // => .Some("japanese")
m.timestamp().map({ move t => std.time.format_rfc3339(t) }) // => .Some("2024-05-01T01:00:00Z")
```

違い: 知らない注記は `tags` に入り、`!` が付いていれば誤り(実物のように関数で差し替えることはできない)。`parse_time` は、`1030` のように月日とも読めるものも時刻とする。年と月だけ、月と日だけの形はない。UTF-16 の入力は扱わない。

### sourcemap

`playground.sourcemap` · #2610 · 縮めた JavaScript や CSS の位置から元の位置を引く表(ソースマップ)を読み書きする。

```blood
let m = playground.sourcemap.parse("{\"version\":3,\"sources\":[\"a.ts\"],\"names\":[\"add\"],\"mappings\":\"AAAA,GAAGA\"}")?
let found = m.lookup(0, 5) ?? fail std.NotFound {}
(found.column, found.origin) // => (3, .Some(playground.sourcemap.Origin { source: 0, line: 0, column: 3, name: .Some(0) }))
m.names[0] // => "add"
playground.sourcemap.find_url("f()\n//# sourceMappingURL=out.js.map") // => .Some("out.js.map")
```

違い: 節に分かれた表(`sections`)は、読むときに 1 つへまとめる。`null` のソースは空の名前ではなく `.None`。版が 3 でないもの、Base64 でない文字、負の位置、32 ビットに収まらない数は誤り。`rangeMappings`・`debugId`・Hermes と RAM bundle の拡張、2 つの表の合成、元の関数名の推測はない。

### tiff

`playground.tiff` · #661 · TIFF と BigTIFF の画像を読む。値の表は `playground.ifd` が読む。

```blood
let data = std.enc.base64_decode_vec(b"SUkqAAgAAAAHAAABAwABAAAAAgAAAAEBAwABAAAAAQAAAAIBAwABAAAACAAAAAYBAwABAAAAAgAAABEBAwABAAAAYgAAABUBAwABAAAAAwAAABcBAwABAAAABgAAAAAAAAAHAAAAAAk=", .Standard)?
let file = playground.tiff.read(move data)?
file.value(0, 259)? // => .None
let image = file.image(0, 1000)?
(image.width, image.color, image.bits) // => (2, .Rgb, 8)
image.samples // => [7, 0, 0, 0, 0, 9]
```

違い: 本物が詰めたまま返す 8 ビット未満の画素や、面ごとに返す色は、1 画素ずつ並べた数にそろえる。パレットの画像も色に直す(本物は断る)。読めるのは 16 ビットまでの整数で、色は灰色・RGB・パレット・CMYK、圧縮は PackBits・LZW・Deflate・CCITT の Group 4。JPEG・ZSTD・WebP の圧縮、小数、YCbCr、Lab と、書き込みはない。同じ番号の値が 2 つあれば、後ではなく先のものを使う。

### zopfli

`playground.zopfli` · #596 · 時間をかけて、できるだけ小さい Deflate・zlib・gzip を作る。

```blood
let options = playground.zopfli.Options {}
let text = std.text.repeat("round and round it goes, ", 40)
let packed = playground.zopfli.deflate(text, options)
packed.len() // => 30
std.compress.deflate.inflate_raw(packed, 1000)?.len() // => 1000
```

違い: 出力は本物と 1 バイトも違わない。一致の探索は区間ごとに 1 度で済ませて使い回す。少しずつ書き込む形はなく、全部を渡して全部を受け取る。1 つの型だけを強制する設定(`BlockType`)もない。

### fax

`playground.fax` · #735 · ファクスの白黒画像(CCITT Group 3 と Group 4)を読み書きする。

```blood
let pixels: [u8] = [0b00011000, 0b00111100, 0b00111100, 0b00011000]
let packed = playground.fax.encode_g4(pixels, 8)
std.text.to_hex(packed) // => "31d3f6a0020020"
playground.fax.decode_g4(packed, 8, 100)? == pixels // => true
```

違い: 行ごとに色の変わる位置を渡すのではなく、1 画素を 1 ビットに詰めた画像を受け渡す。幅に合わない行と、行の途中の終わりの印は誤り。Group 4 を包む TIFF は作らない(読むのは `playground.tiff`)。Group 3 は、本物と同じく 1 次元の行だけで、読むだけ。

### cfb

`playground.cfb` · #854 · 複合ファイル(DOC・XLS・MSG・MSI の入れ物)を読み書きする。

```blood
let w = playground.cfb.Writer.new()
w.add_stream("Data/short", b"hello".to_vec())?
let f = playground.cfb.read(w.finish(false))?
f.stream("/data/SHORT")? // => b"hello".to_vec()
f.entries.len() // => 3
```

違い: 全体を受け取り、全体を作る。開いたファイルの一部だけを書き換える形と、消す操作はない。見落としても読める誤り(兄弟の順、色など)は通すので、本物の `open_strict` にあたる調べ方もない。置き場の深さは 100 まで。

### ttf-parser

`playground.ttf` · #717 · TrueType と OpenType のフォントから、寸法・名前・文字のグリフ・グリフの線を読む。

```blood
let packed = std.enc.base64_decode_vec(b"Y2BkYGBgZwCD5NzEAgiLoQaIpdJzKtOg/GlAbJORmpgC5V8CYrMMoACEy8gBJFQycksqoHwdIMGRk58MkzcB8XMTK6DmM9oACTYQg4GZAeQCHiCPD0g7MjAB+UxgMQhgYmAwNDY9kcLw/z9cjIuBIYVBAVlECaQOiJkYsAAWBuIAM35pRrDhrODQ4mIQZpBjYAgAagIA", .Standard)?
let font = playground.ttf.read(std.compress.deflate.inflate_raw(packed, 1000)?, 0)?
let glyph = font.glyph('A') ?? 0
font.advance(glyph)? // => 512
font.outline(glyph)?[1] // => playground.outline.Segment.Line { x: 200.0, y: 0.0 }
```

違い: 読むのは、cmap・glyf・CFF・kern・name と寸法の表。可変フォントは既定の形で読み、CFF2 は読まない。GSUB・GPOS・色付きや画像のグリフ・グリフの名前・縦書きの寸法はない。空白のグリフの線は、失敗ではなく空。壊れた表は、読める所まで使う。部品を何重にも使って膨らむグリフは、途中で誤りにする。手元の 114 個のフォント(TrueType と CFF、最大 5 万字)の全グリフで、本物と同じ線になることを確かめた。線の型は `playground.outline`、CFF の表だけを読むのは `playground.cff`。
