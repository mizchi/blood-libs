# 文字列の加工・表示・雛形

### natord

`playground.natord` · #2766 · 名前の中の数を値で比べる。`img2` は `img10` の前に来る。

```blood
let files: Vec<str> = ["img12.png", "img10.png", "IMG3.png", "img2.png"]
files.sort_by { (a: str, b: str) -> Ordering => playground.natord.compare(a, b, true) }
files // => ["img2.png", "IMG3.png", "img10.png", "img12.png"]
```

違い: 大文字と小文字を無視するときは 1 文字ずつの対応を使う(`İ` だけ結果が違いうる)。

### version-compare

`playground.version` · #970 · 形の決まっていない版番号の比較。

```blood
playground.version.compare("1.2-rc.10", "1.2")? // => .Less
playground.version.compare("2.10", "2.9.1")? // => .Greater
playground.version.compare("1.2.3", "1.2.9", playground.version.Options { max_depth: .Some(2) })? // => .Equal
```

違い: 本物は数と文字の組を比べずに飛ばすので、順序が推移しない(1.2 = 1.a = 1.3)。こちらは文字を数の前に置く。数の桁数に上限はない。
`gnu_ordering` は無い。

### wildmatch

`playground.wildmatch` · #2464 · `*` と `?` だけの照合。記号は選べる。道筋の照合は `pkg/walk` の glob にあるので、こちらは文全体を見る。

```blood
playground.wildmatch.matches("*.t?t", "notes.txt") // => true
playground.wildmatch.matches("ÉTÉ%_", "été 24", true, '%', '_') // => true
```

### unescaper

`playground.unescaper` · #2795 · `\n` `\x41` `\u{1f600}` `\101` などを元の文字に戻す。

```blood
playground.unescaper.unescape(r#"\x41\u3042\t"#)? // => "Aあ\t"
playground.unescaper.unescape_lossy(r#"\q\n"#) // => "\\q\n"
```

違い: 誤りの位置は `\` のバイト位置。`\x+1` のような符号付きの桁は受けない。`unescape_lossy` は読めない `\` だけを残して続きを読む。

### shellexpand

`playground.shellexpand` · #1381 · `~`、`$NAME`、`${NAME:-既定}` の展開。環境は関数で渡す。

```blood
let home: Option<str> = .Some("/home/mio")
playground.shellexpand.expand("~/work/$$USER/$${EDITOR:-vi}", home, { name => if name == "USER" { .Some("mio") } else { .None } })? // => "/home/mio/work/mio/vi"
playground.shellexpand.tilde("~/x", home) // => "/home/mio/x"
```

違い: `:-` は変数が空のときも既定値を使い、`~$X` は展開しない(どちらも POSIX の通り)。

### slug

`playground.slug` · #2116 · 題名から URL 用の名前を作る。

```blood
playground.slug.slugify("  Hello, Wörld! 日本 2024") // => "hello-world-ri-ben-2024"
```

### deunicode

`playground.deunicode` · #1269 · どの文字も、近い読みの ASCII に直す。

```blood
playground.deunicode.ascii("Straße, 中国 한글 ☃") // => "Strasse, Zhong Guo hangeul snowman"
playground.deunicode.ascii("a\u{e000}", "?") // => "a?"
```

### Inflector

`playground.inflector` · #1058 · 英語の複数形・単数形・序数と、表名・クラス名・外部キー名。snake_case などは `playground.heck` にある。

```blood
playground.inflector.plural("category") // => "categories"
playground.inflector.singular("matrices") // => "matrix"
playground.inflector.table_case("LineItem") // => "line_items"
playground.inflector.foreign_key("shop::LineItem") // => "line_item_id"
playground.inflector.ordinal(22) // => "22nd"
```

違い: 本物の単数形は規則の写し間違いで壊れている(heroes → her、wolves → wof、data → daum)。mouse の複数形も mouseice になる。
こちらは Rails の元の規則に合わせた。最後の語だけを変え、大文字は保つ。

### num-format

`playground.num_format` · #1534 · 542 のロケールの桁区切り。

```blood
playground.num_format.integer(-1234567) // => "-1,234,567"
let german = playground.num_format.locale("de") ?? playground.num_format.Style {}
playground.num_format.format("1234567.5", german)? // => "1.234.567,5"
```

違い: 本物は整数だけ。こちらの `format` は桁数を問わず、小数部のある数も受ける。

### pretty-hex

`playground.pretty_hex` · #2279 · 番地と文字の付いた 16 進の表示。

```blood
let options = playground.pretty_hex.Options { title: false, width: 8 }
playground.pretty_hex.dump(b"Hello, world!", options) // => "0000:   48 65 6c 6c  6f 2c 20 77   Hello, w\n0008:   6f 72 6c 64  21            orld!"
```

違い: 本物は最後の行の番地を見誤り、桁が増える所で番地の幅がずれる。

### termtree

`playground.tree` · #795 · 罫線で描く木。1 つの節に複数行を書ける。

```blood
let src = playground.tree.Tree { text: "src", leaves: [playground.tree.Tree.new("main.rs")] }
let all = playground.tree.Tree { text: "app", leaves: [src, playground.tree.Tree.new("Cargo.toml")] }
"$all" // => "app\n├── src\n│   └── main.rs\n└── Cargo.toml\n"
```

違い: 罫線の種類は選べない。空の葉も 1 行として描く。

### roff

`playground.roff` · #2440 · man ページの組み立て。

```blood
let page = playground.roff.Roff.new()
page.control("TH", ["tool", "1"])
page.text([.Bold("tool"), .Roman(" [--help]")])
page.render().ends_with(".TH tool 1\n\\fBtool\\fR [\\-\\-help]\n") // => true
```

違い: 本物は `.br` の直後の行頭の `.` を退避しない(命令に化ける)。引数の中の引用符と空の引数も正しく書く。

### linkify

`playground.linkify` · #2211 · 文の中の URL とメールアドレスの範囲。前後の句読点や括弧は外す。

```blood
let text = "See http://example.org/a_(b), or mail mio@example.org."
[text[l.start..l.end].clone() for l in playground.linkify.links(text)] // => ["http://example.org/a_(b)", "mio@example.org"]
playground.linkify.links("example.org/x", playground.linkify.Options { needs_scheme: false }).len() // => 1
```

違い: `みんな` や `рф` のような最上位の名前、道筋のない `#`、大文字の `HTTP` も受け、U+3000 などの空白で切る。

### caseless

`playground.caseless` · #1428 · Unicode の定義どおりに大文字と小文字を無視して比べる。`std.text.eq_fold` は 1 文字どうしの対応だけを見る。

```blood
playground.caseless.matches("Straße", "STRASSE") // => true
playground.caseless.canonical_matches("É", "e\u{301}") // => true
playground.caseless.compatibility_matches("㎒ ﬁ", "mhz FI") // => true
```

### unicode-security

`playground.security` · #2210 · 見分けの付かない識別子を探す(UTS #39)。

```blood
playground.security.looks_like("pаypal", "paypal") // => true
playground.security.scripts("pаypal").is_mixed() // => true
playground.security.level("Tokyo東京") // => .HighlyRestrictive
```

### rust-stemmers

`playground.stemmer` · #1603 · 語の活用を落として、検索でまとめる形にする(Snowball)。英独仏西伊葡露と、デンマーク・ノルウェー・スウェーデン語。

```blood
[playground.stemmer.stem(w, .English) for w in ["connect", "connected", "connections"]] // => ["connect", "connect", "connect"]
playground.stemmer.stem("häuser", .German) // => "haus"
```

違い: 入力は小文字で渡す。アラビア・オランダ・フィンランド・ギリシャ・ハンガリー・ルーマニア・タミル・トルコ語は無い。

### tinytemplate

`playground.tinytemplate` · #531 · 分岐と繰り返しだけの小さなテンプレート。

```blood
let t = playground.tinytemplate.Templates.new()
t.add("hi", "Hi {{ for n in names }}{n}{{ if not @last }}, {{ endif }}{{ endfor }}!")?
t.render("hi", std.json.decode<std.json.Value>("{\"names\":[\"Mio\",\"<Rei>\"]}")?)? // => "Hi Mio, &lt;Rei&gt;!"
```

違い: 本物が落ちる `{{ if not }}` や末尾の `\` を断るか文字として扱う。`@root` も `with` や `call` に渡せて、`@index` などにも書式を付けられる。

### handlebars

`playground.handlebars` · #1424 · Handlebars のテンプレート。部品、行内の部品、`else if`、`as |x i|`、`~`、自作のヘルパーに対応する。

```blood
let h = playground.handlebars.Handlebars.new()
h.add("row", "<li>{{name}}{{#unless @last}};{{/unless}}</li>\n")?
h.add("list", "<ul>\n{{#each users}}\n  {{> row}}\n{{else}}\n  none\n{{/each}}\n</ul>")?
let data = std.json.decode<std.json.Value>("{\"users\":[{\"name\":\"Mio\"},{\"name\":\"A&B\"}]}")?
h.render("list", data)? // => "<ul>\n  <li>Mio;</li>\n  <li>A&amp;B</li>\n</ul>"
```

違い: 食い違うところは handlebars.js 4 に合わせた。配列は `1,2`、オブジェクトは `[object Object]` と描く。`if` は空のオブジェクトを真とみなす。`{{^x}}…{{/x}}` と `{{#x}}…{{/x}}`、`xs.length` が使える。字下げするのは、行を占める部品だけ。文字列の中で逆斜線が効くのは引用符の前だけ。テンプレートの中の配列とオブジェクトの直書き、`log`、自作の修飾子は無い。

### pretty

`playground.pretty` · #2128 · 幅に合わせて改行の位置を選ぶ整形器(Wadler の方式)。

```blood
let args: Vec<playground.pretty.Doc> = [.Text("alpha"), .Text("beta")]
let items = playground.pretty.join(args, .Concat([.Text(","), .Line]))
let call: playground.pretty.Doc = .Group([.Text("f("), .Nest(2, [.Break, .Concat(items)]), .Break, .Text(")")])
playground.pretty.render(call) // => "f(alpha, beta)"
playground.pretty.render(call, 10) // => "f(\n  alpha,\n  beta\n)"
```

違い: 文書は列挙型の値として書く。空の行に字下げの空白を残さない。何も描かない `Align` は、前の改行の字下げを変えない。その場の桁から文書を作る関数(`column`、`width`)は無く、`Align` だけがある。

### annotate-snippets

`playground.diagnostic` · #833 · 原文の位置を指すエラー表示。rustc と同じ形で描く。

```blood
let source = "let a: u8 = \"x\";\n"
let label = playground.diagnostic.Label { start: 12, end: 15, text: "expected `u8`" }
let code = playground.diagnostic.Excerpt { source: source, labels: [label], path: "a.rs", line: 7 }
let error = playground.diagnostic.Group { level: .Error, code: "E0308", title: "mismatched types", parts: [.Code(code)] }
playground.diagnostic.render([error]) // => "error[E0308]: mismatched types\n --> a.rs:7:13\n  |\n7 | let a: u8 = \"x\";\n  |             ^^^ expected `u8`"
```

違い: 修正案の差分(`Patch`)、1 行だけの短い表示、図を使わない表示、段階の名前の差し替えは無い。範囲外や文字の途中の位置は、落ちずに手前へ寄せる。題、印、注の制御文字は、どれも見える記号に変える。重なる範囲には必ず別の深さを付け、行番号の桁は、表示する最後の行に合わせる。長い下線の中を省くのは、その行に印が 1 つのときだけ。
