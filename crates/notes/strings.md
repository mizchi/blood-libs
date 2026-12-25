# Text processing, display and templates

### natord

`playground.natord` · #2766 · Compares the numbers inside names by value. `img2` comes before `img10`.

```blood
let files: Vec<str> = ["img12.png", "img10.png", "IMG3.png", "img2.png"]
files.sort_by { (a: str, b: str) -> Ordering => playground.natord.compare(a, b, true) }
files // => ["img2.png", "IMG3.png", "img10.png", "img12.png"]
```

Differences: Ignoring case uses the one-to-one mapping of characters (only `İ` can come out differently).

### version-compare

`playground.version` · #970 · Compares version numbers that have no fixed form.

```blood
playground.version.compare("1.2-rc.10", "1.2")? // => .Less
playground.version.compare("2.10", "2.9.1")? // => .Greater
playground.version.compare("1.2.3", "1.2.9", playground.version.Options { max_depth: .Some(2) })? // => .Equal
```

Differences: The crate skips a number paired with letters instead of comparing them, so its order is not transitive (1.2 = 1.a = 1.3). Here letters come before numbers. Numbers can have any number of digits.
There is no `gnu_ordering`.

### wildmatch

`playground.wildmatch` · #2464 · Matching with only `*` and `?`. The symbols can be chosen. Matching of paths is in the glob of `pkg/walk`, so this looks at the whole text.

```blood
playground.wildmatch.matches("*.t?t", "notes.txt") // => true
playground.wildmatch.matches("ÉTÉ%_", "été 24", true, '%', '_') // => true
```

### unescaper

`playground.unescaper` · #2795 · Turns `\n`, `\x41`, `\u{1f600}`, `\101` and the like back into the characters they stand for.

```blood
playground.unescaper.unescape(r#"\x41\u3042\t"#)? // => "Aあ\t"
playground.unescaper.unescape_lossy(r#"\q\n"#) // => "\\q\n"
```

Differences: The position of an error is the byte position of the `\`. Digits with a sign, as in `\x+1`, are refused. `unescape_lossy` leaves only the `\` it cannot read and goes on.

### shellexpand

`playground.shellexpand` · #1381 · Expands `~`, `$NAME` and `${NAME:-default}`. The environment is passed as a function.

```blood
let home: Option<str> = .Some("/home/mio")
playground.shellexpand.expand("~/work/$$USER/$${EDITOR:-vi}", home, { name => if name == "USER" { .Some("mio") } else { .None } })? // => "/home/mio/work/mio/vi"
playground.shellexpand.tilde("~/x", home) // => "/home/mio/x"
```

Differences: `:-` uses the default also when the variable is empty, and `~$X` is not expanded (both as in POSIX).

### slug

`playground.slug` · #2116 · Makes a name for a URL out of a title.

```blood
playground.slug.slugify("  Hello, Wörld! 日本 2024") // => "hello-world-ri-ben-2024"
```

### deunicode

`playground.deunicode` · #1269 · Turns any character into ASCII that reads much the same.

```blood
playground.deunicode.ascii("Straße, 中国 한글 ☃") // => "Strasse, Zhong Guo hangeul snowman"
playground.deunicode.ascii("a\u{e000}", "?") // => "a?"
```

### Inflector

`playground.inflector` · #1058 · English plurals, singulars and ordinals, and the names of tables, classes and foreign keys. Styles such as snake_case are in `playground.heck`.

```blood
playground.inflector.plural("category") // => "categories"
playground.inflector.singular("matrices") // => "matrix"
playground.inflector.table_case("LineItem") // => "line_items"
playground.inflector.foreign_key("shop::LineItem") // => "line_item_id"
playground.inflector.ordinal(22) // => "22nd"
```

Differences: Singulars in the crate are broken by mistakes in copying the rules (heroes → her, wolves → wof, data → daum). The plural of mouse also becomes mouseice.
Here the original rules of Rails are followed. Only the last word changes, and capitals are kept.

### num-format

`playground.num_format` · #1534 · Digit grouping for 542 locales.

```blood
playground.num_format.integer(-1234567) // => "-1,234,567"
let german = playground.num_format.locale("de") ?? playground.num_format.Style {}
playground.num_format.format("1234567.5", german)? // => "1.234.567,5"
```

Differences: The crate takes only integers. `format` here takes any number of digits, and numbers with a fraction too.

### pretty-hex

`playground.pretty_hex` · #2279 · Shows bytes in hexadecimal with addresses and characters.

```blood
let options = playground.pretty_hex.Options { title: false, width: 8 }
playground.pretty_hex.dump(b"Hello, world!", options) // => "0000:   48 65 6c 6c  6f 2c 20 77   Hello, w\n0008:   6f 72 6c 64  21            orld!"
```

Differences: The crate misjudges the address of the last line, so the width of the addresses is off where a digit is gained.

### termtree

`playground.tree` · #795 · Trees drawn with box characters. A node can have several lines.

```blood
let src = playground.tree.Tree { text: "src", leaves: [playground.tree.Tree.new("main.rs")] }
let all = playground.tree.Tree { text: "app", leaves: [src, playground.tree.Tree.new("Cargo.toml")] }
"$all" // => "app\n├── src\n│   └── main.rs\n└── Cargo.toml\n"
```

Differences: The style of the lines cannot be chosen. An empty leaf is drawn as a line too.

### roff

`playground.roff` · #2440 · Builds man pages.

```blood
let page = playground.roff.Roff.new()
page.control("TH", ["tool", "1"])
page.text([.Bold("tool"), .Roman(" [--help]")])
page.render().ends_with(".TH tool 1\n\\fBtool\\fR [\\-\\-help]\n") // => true
```

Differences: The crate does not escape a `.` at the start of the line right after `.br` (it turns into a command). Quotes inside arguments and empty arguments are written correctly too.

### linkify

`playground.linkify` · #2211 · The ranges of URLs and email addresses in text. Punctuation and brackets around them are left out.

```blood
let text = "See http://example.org/a_(b), or mail mio@example.org."
[text[l.start..l.end].clone() for l in playground.linkify.links(text)] // => ["http://example.org/a_(b)", "mio@example.org"]
playground.linkify.links("example.org/x", playground.linkify.Options { needs_scheme: false }).len() // => 1
```

Differences: Top-level names such as `みんな` and `рф`, a `#` without a path and `HTTP` in capitals are accepted too, and blanks such as U+3000 end a link.

### caseless

`playground.caseless` · #1428 · Compares while ignoring case, as Unicode defines it. `std.text.eq_fold` only looks at characters that map one to one.

```blood
playground.caseless.matches("Straße", "STRASSE") // => true
playground.caseless.canonical_matches("É", "e\u{301}") // => true
playground.caseless.compatibility_matches("㎒ ﬁ", "mhz FI") // => true
```

### unicode-security

`playground.security` · #2210 · Finds identifiers that cannot be told apart by eye (UTS #39).

```blood
playground.security.looks_like("pаypal", "paypal") // => true
playground.security.scripts("pаypal").is_mixed() // => true
playground.security.level("Tokyo東京") // => .HighlyRestrictive
```

### rust-stemmers

`playground.stemmer` · #1603 · Strips the endings of words so that a search can group them (Snowball). English, French, German, Spanish, Italian, Portuguese, Russian, Danish, Norwegian and Swedish.

```blood
[playground.stemmer.stem(w, .English) for w in ["connect", "connected", "connections"]] // => ["connect", "connect", "connect"]
playground.stemmer.stem("häuser", .German) // => "haus"
```

Differences: The input has to be lowercase. Arabic, Dutch, Finnish, Greek, Hungarian, Romanian, Tamil and Turkish are not there.

### tinytemplate

`playground.tinytemplate` · #531 · Small templates with only branches and loops.

```blood
let t = playground.tinytemplate.Templates.new()
t.add("hi", "Hi {{ for n in names }}{n}{{ if not @last }}, {{ endif }}{{ endfor }}!")?
t.render("hi", std.json.decode<std.json.Value>("{\"names\":[\"Mio\",\"<Rei>\"]}")?)? // => "Hi Mio, &lt;Rei&gt;!"
```

Differences: `{{ if not }}` and a trailing `\`, which make the crate panic, are refused or treated as text. `@root` can be passed to `with` and `call` too, and `@index` and the like can have a formatter.

### handlebars

`playground.handlebars` · #1424 · Handlebars templates. Supports partials, inline partials, `else if`, `as |x i|`, `~` and helpers of your own.

```blood
let h = playground.handlebars.Handlebars.new()
h.add("row", "<li>{{name}}{{#unless @last}};{{/unless}}</li>\n")?
h.add("list", "<ul>\n{{#each users}}\n  {{> row}}\n{{else}}\n  none\n{{/each}}\n</ul>")?
let data = std.json.decode<std.json.Value>("{\"users\":[{\"name\":\"Mio\"},{\"name\":\"A&B\"}]}")?
h.render("list", data)? // => "<ul>\n  <li>Mio;</li>\n  <li>A&amp;B</li>\n</ul>"
```

Differences: Where the crate disagrees with handlebars.js 4, the latter is followed. An array prints as `1,2` and an object as `[object Object]`. `if` takes an empty object as true. `{{^x}}…{{/x}}`, `{{#x}}…{{/x}}` and `xs.length` work. Only partials that take up a line of their own are indented. In strings, a backslash works only before a quote. There are no array or object literals in templates, no `log`, and no decorators of your own.

### pretty

`playground.pretty` · #2128 · A pretty printer that chooses where to break lines to fit a width (Wadler's method).

```blood
let args: Vec<playground.pretty.Doc> = [.Text("alpha"), .Text("beta")]
let items = playground.pretty.join(args, .Concat([.Text(","), .Line]))
let call: playground.pretty.Doc = .Group([.Text("f("), .Nest(2, [.Break, .Concat(items)]), .Break, .Text(")")])
playground.pretty.render(call) // => "f(alpha, beta)"
playground.pretty.render(call, 10) // => "f(\n  alpha,\n  beta\n)"
```

Differences: Documents are written as values of an enum. No indentation is left on empty lines. An `Align` that draws nothing does not change the indentation of the line break before it. There are no functions that build a document from the current column (`column`, `width`), only `Align`.

### annotate-snippets

`playground.diagnostic` · #833 · Error reports that point at places in the source text. Drawn in the same form as rustc.

```blood
let source = "let a: u8 = \"x\";\n"
let label = playground.diagnostic.Label { start: 12, end: 15, text: "expected `u8`" }
let code = playground.diagnostic.Excerpt { source: source, labels: [label], path: "a.rs", line: 7 }
let error = playground.diagnostic.Group { level: .Error, code: "E0308", title: "mismatched types", parts: [.Code(code)] }
playground.diagnostic.render([error]) // => "error[E0308]: mismatched types\n --> a.rs:7:13\n  |\n7 | let a: u8 = \"x\";\n  |             ^^^ expected `u8`"
```

Differences: There are no suggested-fix diffs (`Patch`), no short form on one line, no form without graphics, and no custom names for levels. A position out of range or inside a character is moved back instead of causing a panic. Control characters in titles, labels and notes are all turned into visible symbols. Ranges that overlap always get different depths, and the line numbers are as wide as the last line shown needs. The middle of a long underline is cut only when that line has a single label.
