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

### hound

`playground.wav` · #2313 · WAV の整数と小数の標本を、丸めずに読み書きする。`pkg/audio` は 2 チャンネルまでの f32 に直すので、元の値や多チャンネルが要るときに使う。

```blood
let w = playground.wav.Wav { rate: 48000, channels: 3, bits: 24, samples: .Int([1, -1, 8388607]) }
let back = playground.wav.read(w.write()?)?
let .Int(xs) = back.samples else { assert false; return }
xs // => [1, -1, 8388607]
```

違い: 有効なビットが入れ物より少ないとき、仕様どおり上の桁から読む(実物は 32 ビット中の 24 ビットを下の桁から読む)。奇数の長さの塊には詰め物を付け、読むときも飛ばす。途中で切れたデータは誤り。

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
