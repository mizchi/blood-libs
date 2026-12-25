# Web, configuration, serde formats and symbol names

### rustc-demangle

`playground.demangle` · #382 · Turns Rust symbol names back into readable form. Both the legacy and the v0 scheme.

```blood
playground.demangle.demangle("_RNvCskwGfYPst2Cb_3foo3bar") // => .Some("foo::bar")
playground.demangle.demangle_all("at _ZN4core3fmt5write17h0123456789abcdefE+0x10") // => "at core::fmt::write+0x10"
```

Differences: A broken back reference or nesting that is too deep gives `.None`, not a half-finished name.

### cssparser

`playground.css` · #715 · The tokens of CSS, its rules and declarations, and `2n+1`.

```blood
let rules = playground.css.parse("@media print { a:hover { color: red ! important } }")
rules[0].at // => .Some("media")
playground.css.to_css(rules[0].prelude) // => "print"
playground.css.parse_nth("odd") // => .Some((2, 1))
```

Differences: Numbers keep the spelling they had, and `number` turns them into `f64` (the crate uses `f32`). Returns a tree instead of having you implement parser traits.

### json-patch

`playground.json_patch` · #799 · Makes and applies JSON patches (RFC 6902, and Merge Patch, RFC 7396).

```blood
let (a, b) = (std.json.decode<std.json.Value>("{\"k\": [1, 2]}")?, std.json.decode<std.json.Value>("{\"k\": [1, 9, 2]}")?)
let patch = playground.json_patch.diff(a, b)
"${playground.json_patch.to_value(patch)}" // => "[{\"op\":\"add\",\"path\":\"/k/1\",\"value\":9}]"
playground.json_patch.apply(a, patch)? // => b
```

Differences: `test` compares numbers by value, so `1` and `1.0` are equal (as the RFC says). After a failure the document is as it was before. The crate can panic while rolling back.

### jsonptr

`playground.json_patch` · #817 · Points at places inside JSON in the form `/a/0/b` (RFC 6901).

```blood
let doc = std.json.decode<std.json.Value>("{\"a\": [1, {\"b/c\": 2}]}")?
"${playground.json_patch.find(doc, "/a/1/b~1c")? ?? .Null}" // => "2"
```

### selectors

`playground.selectors` · #791 · Finds nodes in a tree with CSS selectors. Any tree that implements `Tree` will do.

```blood
let list = playground.selectors.parse("#a .b[c] > d:is(e, #f)")?
list[0].specificity() // => (2, 2, 1)
playground.selectors.matches(playground.selectors.parse("li:first-child + li:not(.x)")?, Items {}, 2) // => true
priv struct Items {}
impl playground.selectors.Tree for Items {
    // Node 0 is the ul, and nodes 1 to 3 are the li inside it.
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

Differences: Of namespaces, only `*|` is read. States such as `:hover` and pseudo-elements are not read (the same as scraper). Mismatched kinds of brackets inside `:is` make the whole selector invalid, as the specification says.

### html5ever

`playground.html` · #569, markup5ever #564 · Parses HTML into a tree by the same rules as browsers, and writes it back out.

```blood
let page = playground.html.parse("<title>t</title><p class=a>1 &amp; <b>2<p>3")
page.to_html() // => "<html><head><title>t</title></head><body><p class=\"a\">1 &amp; <b>2</b></p><p><b>3</b></p></body></html>"
let list = playground.selectors.parse("p.a > b")?
let found = playground.selectors.select(list, page, page.root() ?? 0)
[page.text(n) for n in found] // => ["2"]
playground.html.parse_fragment("<td>1<td>2", "tr").to_html() // => "<td>1</td><td>2</td>"
```

Differences: The tree type is fixed and cannot be replaced. The input is taken all at once. No list of errors is produced. The contents of `<template>` are written out too.
The crate drops a BOM right after `</script>`. Its rule for dropping the newline after `<pre>` also misses a newline whose `;` was forgotten, as in `&#10`. Both follow the specification here.

### publicsuffix

`playground.public_suffix` · #1384 · Where the part of a domain that anyone can register under ends. Used for the scope of cookies, for example.

```blood
let rules = playground.public_suffix.Rules.parse("// ===BEGIN ICANN DOMAINS===\ncom\njp\n*.kawasaki.jp\n!city.kawasaki.jp")?
rules.domain("www.example.com") // => .Some("example.com")
rules.domain("a.b.c.kawasaki.jp") // => .Some("b.c.kawasaki.jp")
rules.suffix("city.kawasaki.jp") // => .Some("kawasaki.jp")
```

Differences: The list of rules is not included: pass in the text of [publicsuffix.org](https://publicsuffix.org/list/). Upper and lower case are the same.

### graphql-parser

`playground.graphql` · #2274 · Reads and writes GraphQL queries and schemas.

```blood
let document = playground.graphql.parse("query Q($$id: ID!) { user(id: $$id) { name } }")?
playground.graphql.print(document) // => "query Q($$id: ID!) {\n  user(id: $$id) {\n    name\n  }\n}\n"
playground.graphql.minify("{ user { name, age } }")? // => "{user{name age}}"
```

Differences: Numbers keep the spelling they had. Reads forms that are in the specification but that the crate does not read (`extend schema`, directives on variables and so on), and refuses a fragment named `on`. Nesting goes up to 100 levels.

### resolv-conf

`playground.resolv_conf` · #940 · Reads `/etc/resolv.conf`: which name servers to ask, and how.

```blood
let config = playground.resolv_conf.parse("nameserver 1.1.1.1\nsearch corp.example\noptions ndots:2 rotate")?
config.servers[0].address.text() // => "1.1.1.1"
config.suffixes() // => ["corp.example"]
(config.ndots, config.has(.Rotate)) // => (2, true)
let (_, problems) = playground.resolv_conf.read("nameserver x")
problems[0].line // => 1
```

Differences: Line numbers start at 1 (the crate starts at 0). Interface names with characters other than letters and digits are accepted, as in `fe80::1%br-lan`. There is nothing to derive the domain from the host name.

### cesu8

`playground.cesu8` · #933 · CESU-8, and the modified UTF-8 that Java class files and JNI use.

```blood
playground.cesu8.encode("\0é", true) // => [0xc0, 0x80, 0xc3, 0xa9]
playground.cesu8.decode([0xed, 0xa0, 0x81, 0xed, 0xb0, 0x81])? // => "\u{10401}"
```

### bincode

`playground.bincode` · #498, postcard #724 · The binary data that Rust programs write with serde. Reads and writes bincode 1, bincode 2 and postcard.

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

Differences: Reading and writing cannot be derived from a type: values are read one at a time in the order they were written. For bincode only the default configuration is supported, without big-endian or 128-bit numbers. For the COBS of postcard, use `playground.cobs`.
