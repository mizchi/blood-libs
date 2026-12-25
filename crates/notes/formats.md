# Data formats and HTTP

### json5

`playground.json5` · #1321 · JSON for writing by hand. Reads comments, unquoted keys, single quotes and trailing commas, and returns a `std.json.Value`.

```blood
let v = playground.json5.parse("{ port: 0x1F90, 'hosts': ['a', 'b',], ratio: .5, }")?
std.json.encode(v) // => "{\"port\":8080,\"hosts\":[\"a\",\"b\"],\"ratio\":0.5}"
playground.json5.to_str(playground.json5.parse("{'a-b': [1]}")?) // => "{\n  \"a-b\": [\n    1,\n  ],\n}"
```

Differences: Nesting goes up to 128 levels (the crate has no limit, and deep input overflows the stack). Numbers are not turned into `f64`: their spelling is kept, in the form JSON uses. `NaN` and `Infinity` stay as names and become `null` when written as JSON.

### json-strip-comments

`playground.json_comments` · #2862 · Blanks out comments and trailing commas in the JSON of configuration files. The positions of the characters do not change.

```blood
playground.json_comments.strip("{\"b\": [1, 2,], /* two */ }")? // => "{\"b\": [1, 2 ]            }"
```

Differences: Newlines inside `/* */` are kept (the crate makes them spaces, which shifts line numbers). A comma without a value, as in `[,]`, is not removed. An unclosed string or comment is always an error.

### serde_json_canonicalizer

`playground.json_canonical` · #1465 · The canonical form of RFC 8785. Equal values give equal bytes, so it can be signed or hashed.

```blood
let v = std.json.Value.parse("{\"b\": 1.0, \"a\": 1E30}")?
playground.json_canonical.to_str(v)? // => "{\"a\":1e+30,\"b\":1}"
```

### rust-ini

`playground.ini` · #1057 · INI files. Reads quoted values, escapes such as `\n` and continued lines, and writes them so that they read back as the same values.

```blood
let ini = playground.ini.parse("[server]\nhost = example.org\ntext = \" a \\\n b\"\n")?
ini.get("server", "host") // => .Some("example.org")
playground.ini.to_str(ini) // => "[server]\nhost=example.org\ntext=\" a  b\"\n"
```

Differences: A line without `=`, and extra characters after `]`, are errors (the crate joins such a line with the next into one key). Indented comments are read as comments too. Values with blanks at either end are written in quotes (the crate leaves the quotes out, so they do not read back). `[]` gets the empty name, the same as what comes before the first section.

### serde_qs

`playground.nested_query` · #1449 · Converts between nested query strings such as `a[b][]=1` and `std.json.Value`.

```blood
let v = playground.nested_query.parse("user[name]=Ann+B&user[tags][]=x&user[tags][]=y")?
std.json.encode(v) // => "{\"user\":{\"name\":\"Ann B\",\"tags\":[\"x\",\"y\"]}}"
playground.nested_query.to_str(v)? // => "user[name]=Ann+B&user[tags][0]=x&user[tags][1]=y"
```

Differences: Keys are in the order they first came (the crate does the same if you choose `indexmap`). Numbers that do not run on from 0 become names in an `object` (an error in the crate). `007` is not the same as 7: it stays as a name. A broken `%` is kept as a character.

### rlp

`playground.rlp` · #1915 · The RLP of Ethereum. Writes nested byte strings and lists in the only form there is.

```blood
let v = playground.rlp.Value.List { items: [.Bytes { data: b"cat".to_vec() }, playground.rlp.uint(1024)] }
std.enc.hex_str(playground.rlp.encode(v)) // => "c783636174820400"
playground.rlp.decode(playground.rlp.encode(v))? is .List { items } && items[1].as_u64() == .Some(1024) // => true
```

Differences: `decode` also checks that lengths and contents fit exactly throughout (the crate checks only the parts you look at). Nesting goes up to 128 levels.

### bson

`playground.bson` · #2353 · The documents of MongoDB. Reads and writes every type, including those no longer in use.

```blood
let doc = playground.bson.Document { entries: [("n", .Int32 { value: 7 }), ("tags", .List { items: [.Str { value: "a" }] })] }
let back = playground.bson.decode(playground.bson.encode(doc)?)?
back.get("n") is .Some(.Int32 { value: 7 }) // => true
```

Differences: When a key appears twice, both are kept. A Decimal128 is passed as its 16 bytes (it is not turned into a decimal string). Nesting goes up to 128 levels. There is no Extended JSON.

### parity-scale-codec

`playground.scale` · #1736 · The SCALE of Polkadot. Writes lengths and integers marked as compact in as few bytes as they fit in.

```blood
let out: Vec<u8> = []
playground.scale.push_compact(mut out, 16384)
playground.scale.push_str(mut out, "né")
let r = playground.scale.Reader.new(out)
r.compact()? // => 16384
r.str()? // => "né"
r.finish()?
```

Differences: Instead of deriving, values are written and read one at a time. Compact integers go up to 64 bits.

### borsh

`playground.borsh` · #472 · The Borsh of NEAR and Solana. Each value has only one form, so it can be hashed.

```blood
let out: Vec<u8> = []
out.push_u16_le(258)
playground.borsh.push_str(mut out, "né")
let r = playground.borsh.Reader.new(out)
r.u16()? // => 258
r.str()? // => "né"
r.finish()?
```

Differences: Instead of deriving, values are written and read one at a time.

### data-url

`playground.data_url` · #938 · Reads `data:` URLs by the same rules as browsers (WHATWG). `parse_mime` reads just the name of a type.

```blood
let icon = playground.data_url.parse("data:image/svg+xml;charset=UTF-8;base64,PHN2Zy8+#top")?
icon.mime.param("charset") // => .Some("UTF-8")
icon.data // => b"<svg/>".to_vec()
icon.fragment // => .Some("top")
```

Differences: A newline in the middle of a `%`, as in `%4␊1`, is removed first (the crate reads before removing it). Parameter names are lowercased before looking for duplicates (the crate keeps both if the case differs).

### http-range-header

`playground.http_range` · #912 · Reads the `Range` header and turns it into ranges for the size of the file. Several ranges work too.

```blood
let parts = playground.http_range.resolve(playground.http_range.parse("bytes=0-499, 1000-")?, 1200)?
[(p.start, p.end) for p in parts] // => [(0, 500), (1000, 1200)]
```

Differences: An empty file has no range that can be answered (the crate returns 0..=0). Blanks around commas, leading zeros and the spelling `Bytes` are accepted, as in RFC 9110.

### http-auth

`playground.http_auth` · #2398 · Reads `WWW-Authenticate` and makes the answers for Basic and Digest (MD5, SHA-256, `-sess`, `auth-int`, `userhash`).

```blood
let r = playground.http_auth.Request { method: "GET", uri: "/", user: "Aladdin", password: "open sesame" }
playground.http_auth.respond("Basic realm=\"x\"", r, "")? // => "Basic QWxhZGRpbjpvcGVuIHNlc2FtZQ=="
playground.http_auth.parse("Digest realm=\"x\", nonce=\"1\"")?[0].param("nonce") // => .Some("1")
```

Differences: A token68, as in `Negotiate YII=`, can be read. `auth-int` uses the hash of the body (the crate uses the body itself, which does not match RFC 7616). SHA-512-256 is not in `std` and is not supported. The caller passes the `cnonce`.

### sfv

`playground.structured_fields` · #2420 · The syntax that newer HTTP headers share (RFC 9651). Reads and writes items, lists and dictionaries.

```blood
let priority = playground.structured_fields.parse_dictionary("u=2, i;q=0.50")?
priority[0].1 is .One { item } && item.value is .Integer { value: 2 } // => true
playground.structured_fields.dictionary_to_str(priority)? // => "u=2, i;q=0.5"
```

### multer

`playground.multipart` · #845 · Reads multipart/form-data, which browsers use to send files.

```blood
playground.multipart.boundary("multipart/form-data; boundary=x") // => .Some("x")
let form = "--x\r\nContent-Disposition: form-data; name=\"f\"; filename=\"a.txt\"\r\n\r\nこんにちは\r\n--x--"
let field = playground.multipart.parse(form, "x")?[0]
field.file_name // => .Some("a.txt")
field.text() // => "こんにちは"
```

Differences: Reads everything at once (there is no API for reading bit by bit). The first boundary counts only at the start of a line, and `filename=` inside quotes is not picked up.

### mailparse

`playground.mail` · #2834 · Reads the headers, MIME tree, bodies, dates and address lists of emails.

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

Differences: A date that does not exist is an error, and dates before 1970 are read too. Line breaks and non-ASCII bytes in a quoted-printable body stay as they are. Empty entries in an address list are skipped.

### iri-string

`playground.iri` · #730 · Reads the URIs of RFC 3986 and the IRIs of RFC 3987, resolves relative references and normalizes.

```blood
let base = playground.iri.parse("http://例え.jp/a/b?q")?
let i = playground.iri.resolve(base, playground.iri.parse("../c#d")?)?
"$i" // => "http://例え.jp/c#d"
i.host() // => .Some("例え.jp")
"${playground.iri.normalize(playground.iri.parse("HTTP://A.com/%7Eb/./c")?)}" // => "http://a.com/~b/c"
```

Differences: There are no URI Templates (RFC 6570). ASCII letters are lowercased even in a host that has other characters. For the addresses of web pages use `std.url`, which follows the WHATWG rules.

### ron

`playground.ron` · #1154 · Reads and writes RON, the notation for Rust data, as a tree of named values.

```blood
let v = playground.ron.parse("Scene(name: \"家\", size: (3, 4), color: Some(Red))")?
v.get("size") is .Some(.Tuple { items, .. }) && items[1].as_i64() == .Some(4) // => true
playground.ron.to_str(v) // => "Scene(name:\"家\",size:(3,4),color:Some(Red))"
```

Differences: Unlike `Value` in the crate, it keeps the names of structs and enums, the difference between tuples and lists, and the order. Ranges such as `1..5` are not read.

### jsonpath-rust

`playground.jsonpath` · #1065 · Picks values, or where they are, out of JSON with JSONPath (RFC 9535).

```blood
let shop = std.json.Value.parse("{\"items\": [{\"name\": \"茶\", \"price\": 300}, {\"name\": \"菓子\", \"price\": 900}]}")?
let cheap = playground.jsonpath.parse("$.items[?@.price < 500].name")?
let names = cheap.query(shop)?
names[0].as_str() // => .Some("茶")
cheap.locate(shop)? // => ["$['items'][0]['name']"]
```

Differences: It only selects: there is no changing or deleting. Where the crate departs from the RFC, the RFC is followed: `count` of an empty list is 0, and `[a, b]` lists its results value by value, for example. The functions the crate adds, such as `in` and `any_of`, are not there.

### plist

`playground.plist` · #751 · Reads and writes the settings files of Apple (plist), both as XML and in binary form.

```blood
let v = playground.plist.parse("<plist version=\"1.0\"><dict><key>幅</key><integer>640</integer></dict></plist>")?
v is .Dict { entries } && entries.get("幅")? is .Int { size: 640, .. } // => true
playground.plist.parse(playground.plist.to_binary(v))? is .Dict { .. } // => true
playground.plist.to_xml(playground.plist.int(-1))?.contains("<integer>-1</integer>") // => true
```

Differences: The old text form (ASCII) is not read. Malformed XML, and characters that XML cannot hold, are errors. A binary file that points to the same part so often that it swells enormously is refused as well.

### jsonschema

`playground.json_schema` · #704 · Checks a JSON value against the rules of a JSON Schema (draft 2020-12) and returns where rules are broken.

```blood
let rules = std.json.Value.parse("{\"properties\": {\"年\": {\"type\": \"integer\", \"minimum\": 0}}, \"required\": [\"名\"]}")?
let schema = playground.json_schema.compile(rules)?
schema.accepts(std.json.Value.parse("{\"名\": \"花\", \"年\": 3}")?)? // => true
let found = schema.check(std.json.Value.parse("{\"年\": -1}")?)?
found[0].missing // => .Some("名")
"${found[1].value} ${found[1].rule}" // => "/年 /properties/年/minimum"
```

Differences: Reads only draft 2020-12, and a reference out of the document is an error. `format` and `content…` are not checked (nor does the crate by default for 2020-12).
`compile` finds broken references even in `$defs` that are not used. The place of a rule is always given from the root of the document.
A property that is not allowed counts as one problem for each such value, not one for the whole object. For rules whose references go round without moving on in the value, it returns `Loop` instead of an answer.
