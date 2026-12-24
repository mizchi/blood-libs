# Web・設定・serde の形式・シンボル名

### rustc-demangle

`playground.demangle` · #382 · Rust のシンボル名を読める形に戻す。古い形式と v0 の両方。

```blood
playground.demangle.demangle("_RNvCskwGfYPst2Cb_3foo3bar") // => .Some("foo::bar")
playground.demangle.demangle_all("at _ZN4core3fmt5write17h0123456789abcdefE+0x10") // => "at core::fmt::write+0x10"
```

違い: 壊れた後方参照や深すぎる入れ子は、途中まで書いたものではなく `.None` を返す。

### cssparser

`playground.css` · #715 · CSS の字句、規則と宣言、`2n+1` の読み取り。

```blood
let rules = playground.css.parse("@media print { a:hover { color: red ! important } }")
rules[0].at // => .Some("media")
playground.css.to_css(rules[0].prelude) // => "print"
playground.css.parse_nth("odd") // => .Some((2, 1))
```

違い: 数は書かれた綴りのまま持ち、`number` で `f64` にする(実物は `f32`)。読み取り器を継承する形ではなく、木を返す。

### json-patch

`playground.json_patch` · #799 · JSON の差分を作り、当てる(RFC 6902 と、Merge Patch の RFC 7396)。

```blood
let (a, b) = (std.json.decode<std.json.Value>("{\"k\": [1, 2]}")?, std.json.decode<std.json.Value>("{\"k\": [1, 9, 2]}")?)
let patch = playground.json_patch.diff(a, b)
"${playground.json_patch.to_value(patch)}" // => "[{\"op\":\"add\",\"path\":\"/k/1\",\"value\":9}]"
playground.json_patch.apply(a, patch)? // => b
```

違い: `test` は数を値で比べ、`1` と `1.0` を同じとみなす(RFC の決まり)。失敗すると文書は元のまま。実物は、巻き戻しで異常終了することがある。

### jsonptr

`playground.json_patch` · #817 · JSON の中の場所を `/a/0/b` の形で指す(RFC 6901)。

```blood
let doc = std.json.decode<std.json.Value>("{\"a\": [1, {\"b/c\": 2}]}")?
"${playground.json_patch.find(doc, "/a/1/b~1c")? ?? .Null}" // => "2"
```

### selectors

`playground.selectors` · #791 · CSS のセレクタで木を探す。`Tree` を実装した木なら何でもよい。

```blood
let list = playground.selectors.parse("#a .b[c] > d:is(e, #f)")?
list[0].specificity() // => (2, 2, 1)
playground.selectors.matches(playground.selectors.parse("li:first-child + li:not(.x)")?, Items {}, 2) // => true
priv struct Items {}
impl playground.selectors.Tree for Items {
    // 0 番が ul で、1〜3 番がその中の li。
    fn html(_: Items) -> bool { true }
    fn name(_: Items, node: u64) -> str { if node == 0 { "ul" } else { "li" } }
    fn attribute(_: Items, _: u64, _: str) -> Option<str> { .None }
    fn parent(_: Items, node: u64) -> Option<u64> { if node == 0 { .None } else { .Some(0) } }
    fn first_child(_: Items, node: u64) -> Option<u64> { if node == 0 { .Some(1) } else { .None } }
    fn next(_: Items, node: u64) -> Option<u64> { if node == 0 || node == 3 { .None } else { .Some(node + 1) } }
    fn previous(_: Items, node: u64) -> Option<u64> { if node < 2 { .None } else { .Some(node - 1) } }
    fn has_text(_: Items, _: u64) -> bool { false }
}
```

違い: 名前空間は `*|` だけ読む。`:hover` のような状態と疑似要素は読まない(scraper と同じ)。`:is` の中で括弧の種類が食い違うと、仕様どおり全体を無効にする。

### html5ever

`playground.html` · #569、markup5ever #564 · HTML を、ブラウザーと同じ決まりで木にして、書き出す。

```blood
let page = playground.html.parse("<title>t</title><p class=a>1 &amp; <b>2<p>3")
page.to_html() // => "<html><head><title>t</title></head><body><p class=\"a\">1 &amp; <b>2</b></p><p><b>3</b></p></body></html>"
let list = playground.selectors.parse("p.a > b")?
let found = playground.selectors.select(list, page, page.root() ?? 0)
[page.text(n) for n in found] // => ["2"]
playground.html.parse_fragment("<td>1<td>2", "tr").to_html() // => "<td>1</td><td>2</td>"
```

違い: 木の型は決まっていて、差し替えられない。入力は全体を一度に受け取る。誤りの一覧は出さない。`<template>` の中身も書き出す。
実物は、`</script>` の直後の BOM を捨てる。また、`<pre>` の後の改行を捨てる決まりが、`&#10` のように `;` を忘れた改行には効かない。どちらも仕様のほうに合わせた。

### publicsuffix

`playground.public_suffix` · #1384 · 誰でも登録できるドメインの境目。Cookie の範囲などに使う。

```blood
let rules = playground.public_suffix.Rules.parse("// ===BEGIN ICANN DOMAINS===\ncom\njp\n*.kawasaki.jp\n!city.kawasaki.jp")?
rules.domain("www.example.com") // => .Some("example.com")
rules.domain("a.b.c.kawasaki.jp") // => .Some("b.c.kawasaki.jp")
rules.suffix("city.kawasaki.jp") // => .Some("kawasaki.jp")
```

違い: 規則の一覧は付かないので、[publicsuffix.org](https://publicsuffix.org/list/) の本文を渡す。大文字と小文字は区別しない。

### graphql-parser

`playground.graphql` · #2274 · GraphQL の問い合わせとスキーマの読み書き。

```blood
let document = playground.graphql.parse("query Q($$id: ID!) { user(id: $$id) { name } }")?
playground.graphql.print(document) // => "query Q($$id: ID!) {\n  user(id: $$id) {\n    name\n  }\n}\n"
playground.graphql.minify("{ user { name, age } }")? // => "{user{name age}}"
```

違い: 数は書かれた綴りのまま持つ。仕様にあって実物が読まない形(`extend schema`、変数のディレクティブなど)を読み、`on` という名前のフラグメントは拒む。入れ子は 100 段まで。

### resolv-conf

`playground.resolv_conf` · #940 · `/etc/resolv.conf` を読む。どのネームサーバーに、どう尋ねるか。

```blood
let config = playground.resolv_conf.parse("nameserver 1.1.1.1\nsearch corp.example\noptions ndots:2 rotate")?
config.servers[0].address.text() // => "1.1.1.1"
config.suffixes() // => ["corp.example"]
(config.ndots, config.has(.Rotate)) // => (2, true)
let (_, problems) = playground.resolv_conf.read("nameserver x")
problems[0].line // => 1
```

違い: 行番号は 1 から数える(実物は 0 から)。`fe80::1%br-lan` のように、英数字でない文字を含む接続名も受け取る。ホスト名からドメインを求める機能はない。

### cesu8

`playground.cesu8` · #933 · CESU-8 と、Java のクラスファイルや JNI が使う変則 UTF-8。

```blood
playground.cesu8.encode("\0é", true) // => [0xc0, 0x80, 0xc3, 0xa9]
playground.cesu8.decode([0xed, 0xa0, 0x81, 0xed, 0xb0, 0x81])? // => "\u{10401}"
```

### bincode

`playground.bincode` · #498、postcard #724 · Rust のプログラムが serde で書くバイナリ。bincode 1・bincode 2・postcard を読み書きする。

```blood
let w = playground.bincode.Writer.new(.Postcard)
w.u32(300)
w.str("hi")
let data = w.finish()
data // => [172, 2, 2, 104, 105]
let r = playground.bincode.Reader.new(data, .Postcard)
(r.u32()?, r.str()?) // => (300, "hi")
r.finish()?
```

違い: 型から読み書きを作る機能はなく、書いた順に 1 つずつ読む。bincode は既定の設定だけで、ビッグエンディアンと 128 ビットの数は扱わない。postcard の COBS は `playground.cobs` を使う。
