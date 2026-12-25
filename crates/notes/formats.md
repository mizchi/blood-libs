# データ形式と HTTP

### json5

`playground.json5` · #1321 · 手書き向けの JSON。注釈、裸の見出し、一重引用符、末尾のコンマを読み、`std.json.Value` を返す。

```blood
let v = playground.json5.parse("{ port: 0x1F90, 'hosts': ['a', 'b',], ratio: .5, }")?
std.json.encode(v) // => "{\"port\":8080,\"hosts\":[\"a\",\"b\"],\"ratio\":0.5}"
playground.json5.to_str(playground.json5.parse("{'a-b': [1]}")?) // => "{\n  \"a-b\": [\n    1,\n  ],\n}"
```

違い: 入れ子は 128 段まで(本物は制限が無く、深いとスタックがあふれる)。数は `f64` に直さず、綴りを JSON の形にして残す。`NaN` と `Infinity` は名前のまま残り、JSON に書くと `null`。

### json-strip-comments

`playground.json_comments` · #2862 · 設定ファイルの JSON から、注釈と末尾のコンマを空白に置き換えて消す。文字の位置は変わらない。

```blood
playground.json_comments.strip("{\"b\": [1, 2,], /* two */ }")? // => "{\"b\": [1, 2 ]            }"
```

違い: `/* */` の中の改行を残す(本物は空白にするので行番号がずれる)。`[,]` のような値の無いコンマは消さない。閉じていない文字列と注釈は常に失敗。

### serde_json_canonicalizer

`playground.json_canonical` · #1465 · RFC 8785 の正準形。同じ値なら同じバイト列になるので、署名やハッシュに使える。

```blood
let v = std.json.Value.parse("{\"b\": 1.0, \"a\": 1E30}")?
playground.json_canonical.to_str(v)? // => "{\"a\":1e+30,\"b\":1}"
```

### rust-ini

`playground.ini` · #1057 · INI ファイル。引用符付きの値、`\n` などのエスケープ、行の継続を読み、同じ値に戻る形で書く。

```blood
let ini = playground.ini.parse("[server]\nhost = example.org\ntext = \" a \\\n b\"\n")?
ini.get("server", "host") // => .Some("example.org")
playground.ini.to_str(ini) // => "[server]\nhost=example.org\ntext=\" a  b\"\n"
```

違い: `=` の無い行と、`]` の後の余分な文字は失敗(本物は次の行とつなげて 1 つの見出しにする)。字下げした注釈も注釈として読む。端に空白のある値は引用符で囲んで書く(本物は囲まないので元に戻らない)。`[]` は最初の節より前と同じ空の名前になる。

### serde_qs

`playground.nested_query` · #1449 · `a[b][]=1` のような入れ子のクエリー文字列と `std.json.Value` を行き来する。

```blood
let v = playground.nested_query.parse("user[name]=Ann+B&user[tags][]=x&user[tags][]=y")?
std.json.encode(v) // => "{\"user\":{\"name\":\"Ann B\",\"tags\":[\"x\",\"y\"]}}"
playground.nested_query.to_str(v)? // => "user[name]=Ann+B&user[tags][0]=x&user[tags][1]=y"
```

違い: 見出しは最初に来た順に並ぶ(本物も `indexmap` を選べば同じ)。0 から続いていない番号は `object` の名前になる(本物は失敗)。`007` は 7 と同じにせず、そのままの名前にする。壊れた `%` は 1 文字として残す。

### rlp

`playground.rlp` · #1915 · Ethereum の RLP。バイト列と一覧の入れ子を、1 通りしかない形で書く。

```blood
let v = playground.rlp.Value.List { items: [.Bytes { data: b"cat".to_vec() }, playground.rlp.uint(1024)] }
std.enc.hex_str(playground.rlp.encode(v)) // => "c783636174820400"
playground.rlp.decode(playground.rlp.encode(v))? is .List { items } && items[1].as_u64() == .Some(1024) // => true
```

違い: 長さと中身が全体でぴったり合うかまで `decode` が確かめる(本物は見た所だけを調べる)。入れ子は 128 段まで。

### bson

`playground.bson` · #2353 · MongoDB の文書。使われなくなった型も含めて、全部の型を読み書きする。

```blood
let doc = playground.bson.Document { entries: [("n", .Int32 { value: 7 }), ("tags", .List { items: [.Str { value: "a" }] })] }
let back = playground.bson.decode(playground.bson.encode(doc)?)?
back.get("n") is .Some(.Int32 { value: 7 }) // => true
```

違い: 同じ見出しが 2 度あっても両方残す。Decimal128 は 16 バイトのまま渡す(10 進の文字列には直さない)。入れ子は 128 段まで。拡張 JSON は無い。

### parity-scale-codec

`playground.scale` · #1736 · Polkadot の SCALE。長さと、印を付けた整数を、入るだけの少ないバイトで書く。

```blood
let out: Vec<u8> = []
playground.scale.push_compact(mut out, 16384)
playground.scale.push_str(mut out, "né")
let r = playground.scale.Reader.new(out)
r.compact()? // => 16384
r.str()? // => "né"
r.finish()?
```

違い: derive の代わりに、値を 1 つずつ書いて読む。圧縮した整数は 64 ビットまで。

### borsh

`playground.borsh` · #472 · NEAR や Solana の Borsh。1 つの値に 1 通りの形しか無いので、ハッシュに使える。

```blood
let out: Vec<u8> = []
out.push_u16_le(258)
playground.borsh.push_str(mut out, "né")
let r = playground.borsh.Reader.new(out)
r.u16()? // => 258
r.str()? // => "né"
r.finish()?
```

違い: derive の代わりに、値を 1 つずつ書いて読む。

### data-url

`playground.data_url` · #938 · `data:` URL をブラウザーと同じ規則(WHATWG)で読む。`parse_mime` は型の名前だけを読む。

```blood
let icon = playground.data_url.parse("data:image/svg+xml;charset=UTF-8;base64,PHN2Zy8+#top")?
icon.mime.param("charset") // => .Some("UTF-8")
icon.data // => b"<svg/>".to_vec()
icon.fragment // => .Some("top")
```

違い: `%4␊1` のように % の途中にある改行を先に除く(本物は除く前に読む)。引数の名前を小文字にしてから重複を調べる(本物は綴りが違うと 2 つ残す)。

### http-range-header

`playground.http_range` · #912 · `Range` 見出しを読み、ファイルの大きさに合わせて範囲にする。複数の範囲も扱う。

```blood
let parts = playground.http_range.resolve(playground.http_range.parse("bytes=0-499, 1000-")?, 1200)?
[(p.start, p.end) for p in parts] // => [(0, 500), (1000, 1200)]
```

違い: 空のファイルには応えられる範囲が無い(本物は 0..=0 を返す)。コンマの前後の空白、先頭の 0、`Bytes` の綴りを RFC 9110 どおり受け入れる。

### http-auth

`playground.http_auth` · #2398 · `WWW-Authenticate` を読み、Basic と Digest(MD5、SHA-256、`-sess`、`auth-int`、`userhash`)の答えを作る。

```blood
let r = playground.http_auth.Request { method: "GET", uri: "/", user: "Aladdin", password: "open sesame" }
playground.http_auth.respond("Basic realm=\"x\"", r, "")? // => "Basic QWxhZGRpbjpvcGVuIHNlc2FtZQ=="
playground.http_auth.parse("Digest realm=\"x\", nonce=\"1\"")?[0].param("nonce") // => .Some("1")
```

違い: `Negotiate YII=` のような token68 を読める。`auth-int` は本文のハッシュを使う(本物は本文をそのまま使い、RFC 7616 と合わない)。SHA-512-256 は std に無いので扱わない。`cnonce` は呼ぶ側が渡す。

### sfv

`playground.structured_fields` · #2420 · 新しい HTTP の見出しに共通の構文(RFC 9651)。値、一覧、辞書を読み書きする。

```blood
let priority = playground.structured_fields.parse_dictionary("u=2, i;q=0.50")?
priority[0].1 is .One { item } && item.value is .Integer { value: 2 } // => true
playground.structured_fields.dictionary_to_str(priority)? // => "u=2, i;q=0.5"
```

### multer

`playground.multipart` · #845 · ブラウザーがファイルを送る multipart/form-data を読む

```blood
playground.multipart.boundary("multipart/form-data; boundary=x") // => .Some("x")
let form = "--x\r\nContent-Disposition: form-data; name=\"f\"; filename=\"a.txt\"\r\n\r\nこんにちは\r\n--x--"
let field = playground.multipart.parse(form, "x")?[0]
field.file_name // => .Some("a.txt")
field.text() // => "こんにちは"
```

違い: 全体をまとめて読む(少しずつ読む API は無い)。最初の境界は行の頭にあるものだけを認め、引用符の中の `filename=` は拾わない。

### mailparse

`playground.mail` · #2834 · メールのヘッダー、MIME の木、本文、日付、宛先の一覧を読む

```blood
let m = playground.mail.parse("Subject: =?utf-8?B?44GT44KT?=\nContent-Transfer-Encoding: base64\n\nSGk=")?
m.header("subject") // => .Some("こん")
m.text()? // => "Hi"
playground.mail.parse_date("Fri, 21 Nov 1997 09:55:06 -0600")? // => 880127706
```

```blood
let to = playground.mail.parse_addresses("\"B, A\" <a@b.c>, x@y")?
to.len() // => 2
```

違い: 無い日付は誤りにし、1970 年より前も読む。quoted-printable の本文の改行と ASCII でないバイトは、そのまま残す。宛先の空の要素は読み飛ばす。

### iri-string

`playground.iri` · #730 · RFC 3986 の URI と RFC 3987 の IRI を読み、相対参照の解決と正規化をする

```blood
let base = playground.iri.parse("http://例え.jp/a/b?q")?
let i = playground.iri.resolve(base, playground.iri.parse("../c#d")?)?
"$i" // => "http://例え.jp/c#d"
i.host() // => .Some("例え.jp")
"${playground.iri.normalize(playground.iri.parse("HTTP://A.com/%7Eb/./c")?)}" // => "http://a.com/~b/c"
```

違い: URI Template(RFC 6570)は無い。ASCII でない文字を含むホストでも、英字は小文字にする。Web ページのアドレスには、WHATWG の規則で読む `std.url` を使う。

### ron

`playground.ron` · #1154 · Rust のデータの書き方 RON を、名前の付いた値の木として読み書きする

```blood
let v = playground.ron.parse("Scene(name: \"家\", size: (3, 4), color: Some(Red))")?
v.get("size") is .Some(.Tuple { items, .. }) && items[1].as_i64() == .Some(4) // => true
playground.ron.to_str(v) // => "Scene(name:\"家\",size:(3,4),color:Some(Red))"
```

違い: 本物の `Value` と違い、構造体や列挙型の名前、組と一覧の区別、順序も残す。`1..5` のような範囲は読まない。

### jsonpath-rust

`playground.jsonpath` · #1065 · JSONPath(RFC 9535)で、JSON の中から値やその場所を選び出す

```blood
let shop = std.json.Value.parse("{\"items\": [{\"name\": \"茶\", \"price\": 300}, {\"name\": \"菓子\", \"price\": 900}]}")?
let cheap = playground.jsonpath.parse("$.items[?@.price < 500].name")?
let names = cheap.query(shop)?
names[0].as_str() // => .Some("茶")
cheap.locate(shop)? // => ["$['items'][0]['name']"]
```

違い: 選ぶだけで、書き換えや削除はしない。`count` に空の並びを渡すと 0、`[a, b]` は値ごとに並べるなど、本物が RFC と違うところは RFC に合わせた。本物が足した `in`・`any_of` などの関数は無い。

### plist

`playground.plist` · #751 · Apple の設定ファイル(plist)を、XML とバイナリーのどちらの形でも読み書きする

```blood
let v = playground.plist.parse("<plist version=\"1.0\"><dict><key>幅</key><integer>640</integer></dict></plist>")?
v is .Dict { entries } && entries.get("幅")? is .Int { size: 640, .. } // => true
playground.plist.parse(playground.plist.to_binary(v))? is .Dict { .. } // => true
playground.plist.to_xml(playground.plist.int(-1))?.contains("<integer>-1</integer>") // => true
```

違い: 古いテキスト形式(ASCII)は読まない。XML として壊れた文書、XML に書けない文字は誤りにする。同じ部品を何度も指して極端に膨らむバイナリーも断る。

### jsonschema

`playground.json_schema` · #704 · JSON の値が JSON Schema(draft 2020-12)の規則に合うかを調べ、破られた規則の場所を返す

```blood
let rules = std.json.Value.parse("{\"properties\": {\"年\": {\"type\": \"integer\", \"minimum\": 0}}, \"required\": [\"名\"]}")?
let schema = playground.json_schema.compile(rules)?
schema.accepts(std.json.Value.parse("{\"名\": \"花\", \"年\": 3}")?)? // => true
let found = schema.check(std.json.Value.parse("{\"年\": -1}")?)?
found[0].missing // => .Some("名")
"${found[1].value} ${found[1].rule}" // => "/年 /properties/年/minimum"
```

違い: draft 2020-12 だけを読み、文書の外への参照は誤りにする。`format` と `content…` は調べない(本物も 2020-12 では既定で調べない)。
使われない `$defs` の中の切れた参照も `compile` が見つける。規則の場所は、いつも文書の根から数える。
許されない名前は、入れ物ごとではなく、その値ごとに 1 件とする。参照が同じ値のまま回る規則には、答えずに `Loop` を返す。
