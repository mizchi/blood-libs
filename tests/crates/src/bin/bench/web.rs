//! bench/web.blood と対になる。
use crate::*;
use serde_json::Value;

type Record = (u32, String, f64, Vec<u16>, Option<u64>);
fn records() -> Vec<Record> {
    let mut dice = Dice::new(40);
    (0..1000).map(|k| (k, dice.pick(WORDS).to_string(), dice.unit(), (0..dice.below(9)).map(|_| dice.next() as u16).collect(), (dice.below(2) == 0).then_some(k as u64 * 77))).collect()
}

fn sheet() -> String {
    let mut dice = Dice::new(41);
    (0..600).map(|k| {
        let rule = format!(".{}-{k} > a:hover, #{} [data-x=\"{k}\"] {{\n  color: #{:06x};\n  margin: {}px auto -{}.5em;\n  background: url(img/{k}.png) no-repeat;\n  width: calc(100% - {}px) !important;\n}}\n",
            dice.pick(&WORDS[20..29]), dice.pick(&WORDS[20..29]), dice.below(1 << 24), dice.below(40), dice.below(9), dice.below(90));
        if k % 10 == 0 { format!("/* group {k} */\n@media (min-width: {k}px) {{\n{rule}}}\n") } else { rule }
    }).collect()
}

fn page() -> String {
    let mut dice = Dice::new(42);
    let mut out = String::from("<!DOCTYPE html><html><head><title>A page</title><meta charset=utf-8></head><body><ul class=menu><li>one<li>two</ul>");
    for k in 0..250 {
        let text = prose(60 + dice.below(200)).replace(", ", " &amp; ");
        out += &match k % 5 {
            0 => format!("<h2 id=h{k}>{}</h2>", dice.pick(WORDS)),
            1 => format!("<table class=\"t{}\"><tr><td>{k}<td>{}</table>", k % 3, dice.pick(WORDS)),
            2 => format!("<div class=\"note {}\"><p>{text}<p><b>x<i>y</b>z</i></div>", dice.pick(WORDS)),
            _ => format!("<p>{text} <a href=\"/p/{k}?a=1&amp;b=2\" title='go'>next</a><br>"),
        };
    }
    out + "</body></html>"
}

fn query() -> String {
    (0..150).map(|k| format!("query Q{k}($id: ID!, $n: Int = {k}) {{\n  user(id: $id) {{\n    ...F\n    name\n    posts(first: $n, by: {{down: true, field: DATE}}) @include(if: true) {{ id title(cut: \"…\") tags }}\n  }}\n}}\n")).collect::<String>()
        + "fragment F on User { id email }\n"
}

const SYMBOLS: &[&str] = &[
    "_ZN4core3fmt9Formatter9write_str17h0123456789abcdefE", "_ZN5alloc7raw_vec19RawVec$LT$T$C$A$GT$7reserve17h0123456789abcdefE",
    "_ZN58_$LT$alloc..string..String$u20$as$u20$core..fmt..Debug$GT$3fmt17h0123456789abcdefE", "_RNvC6_123foo3bar", "_RNvNtCs1234_7mycrate3foo3bar",
    "_RINvNtC3std3mem8align_ofdE", "_RMCs4fqI2P2rA04_13const_genericINtB0_8UnsignedKhb_E", "_RINbNbCskIICzLVDPPb_5alloc5alloc8box_freeDINbNiB4_5boxed5FnBoxuEp6OutputuEL_ECs1iopQbuBiw2_3std",
    "_RINtC8arrayvec8ArrayVechKj7b_E", "_ZN3std2rt10lang_start28_$u7b$$u7b$closure$u7d$$u7d$17h0123456789abcdefE",
];

fn suffixes() -> String {
    let mut out = String::from("// ===BEGIN ICANN DOMAINS===\ncom\njp\nco.jp\n*.ck\n!www.ck\nuk\nco.uk\norg\n");
    for a in 0..40 { for b in WORDS { out += &format!("{}.{}{a}\n", b, ["aa", "bb", "cc", "dd"][a % 4]) } }
    out + "// ===END ICANN DOMAINS===\n// ===BEGIN PRIVATE DOMAINS===\nblogspot.com\ngithub.io\n// ===END PRIVATE DOMAINS===\n"
}
fn hosts() -> Vec<String> {
    let mut dice = Dice::new(43);
    (0..1000).map(|k| format!("www.{}.{}", dice.pick(WORDS), ["example.com", "example.co.jp", "a.b.ck", "www.ck", "someone.blogspot.com", "library.aa0", "unknown"][k % 7])).collect()
}

/// 字句の数と、宣言と規則の数。値は字句の並びとして持つ。
struct Sheet;
type Fail<'i> = cssparser::ParseError<'i, ()>;
enum Item<'i> { Declaration(cssparser::CowRcStr<'i>, Vec<cssparser::Token<'i>>), Rule(Vec<cssparser::Token<'i>>, Vec<Item<'i>>) }

fn tokens<'i>(input: &mut cssparser::Parser<'i, '_>, out: &mut Vec<cssparser::Token<'i>>) {
    use cssparser::Token::*;
    while let Ok(token) = input.next_including_whitespace_and_comments().cloned() {
        let nested = matches!(token, Function(_) | ParenthesisBlock | SquareBracketBlock | CurlyBracketBlock);
        out.push(token);
        if nested {
            let _ = input.parse_nested_block(|i| -> Result<(), Fail> { tokens(i, out); Ok(()) });
            out.push(CloseParenthesis);
        }
    }
}
fn value<'i>(input: &mut cssparser::Parser<'i, '_>) -> Vec<cssparser::Token<'i>> { let mut out = vec![]; tokens(input, &mut out); out }
fn body<'i>(input: &mut cssparser::Parser<'i, '_>) -> Vec<Item<'i>> { cssparser::RuleBodyParser::new(input, &mut Sheet).flatten().collect() }
fn count(items: &[Item]) -> (u64, u64) {
    items.iter().fold((0, 0), |(rules, declarations), x| match x {
        Item::Declaration(name, value) => (rules, declarations + (!name.is_empty() && !value.is_empty()) as u64),
        Item::Rule(prelude, inside) => { let (r, d) = count(inside); (rules + r + !prelude.is_empty() as u64, declarations + d) }
    })
}

impl<'i> cssparser::DeclarationParser<'i> for Sheet {
    type Declaration = Item<'i>;
    type Error = ();
    fn parse_value<'t>(&mut self, name: cssparser::CowRcStr<'i>, input: &mut cssparser::Parser<'i, 't>, _: &cssparser::ParserState) -> Result<Item<'i>, Fail<'i>> { Ok(Item::Declaration(name, value(input))) }
}
impl<'i> cssparser::AtRuleParser<'i> for Sheet {
    type Prelude = Vec<cssparser::Token<'i>>;
    type AtRule = Item<'i>;
    type Error = ();
    fn parse_prelude<'t>(&mut self, _: cssparser::CowRcStr<'i>, input: &mut cssparser::Parser<'i, 't>) -> Result<Self::Prelude, Fail<'i>> { Ok(value(input)) }
    fn rule_without_block(&mut self, prelude: Self::Prelude, _: &cssparser::ParserState) -> Result<Item<'i>, ()> { Ok(Item::Rule(prelude, vec![])) }
    fn parse_block<'t>(&mut self, prelude: Self::Prelude, _: &cssparser::ParserState, input: &mut cssparser::Parser<'i, 't>) -> Result<Item<'i>, Fail<'i>> { Ok(Item::Rule(prelude, body(input))) }
}
impl<'i> cssparser::QualifiedRuleParser<'i> for Sheet {
    type Prelude = Vec<cssparser::Token<'i>>;
    type QualifiedRule = Item<'i>;
    type Error = ();
    fn parse_prelude<'t>(&mut self, input: &mut cssparser::Parser<'i, 't>) -> Result<Self::Prelude, Fail<'i>> { Ok(value(input)) }
    fn parse_block<'t>(&mut self, prelude: Self::Prelude, _: &cssparser::ParserState, input: &mut cssparser::Parser<'i, 't>) -> Result<Item<'i>, Fail<'i>> { Ok(Item::Rule(prelude, body(input))) }
}
impl<'i> cssparser::RuleBodyItemParser<'i, Item<'i>, ()> for Sheet {
    fn parse_qualified(&self) -> bool { true }
    fn parse_declarations(&self) -> bool { true }
}

fn html(dom: markup5ever_rcdom::RcDom) -> Vec<u8> {
    let mut out = vec![];
    let opts = html5ever::serialize::SerializeOpts { traversal_scope: html5ever::serialize::TraversalScope::ChildrenOnly(None), ..Default::default() };
    html5ever::serialize::serialize(&mut out, &markup5ever_rcdom::SerializableHandle::from(dom.document.clone()), opts).unwrap();
    out
}

/// 1 件おきに中身を変える差分。
fn changes(count: usize) -> Value {
    (0..count).flat_map(|k| [
        serde_json::json!({"op": "replace", "path": format!("/{k}/name"), "value": "new"}),
        serde_json::json!({"op": "add", "path": format!("/{k}/tags/0"), "value": k}),
        serde_json::json!({"op": "remove", "path": format!("/{k}/note")}),
    ]).collect()
}

pub fn all() -> Vec<Bench> {
    vec![
        bench("bincode.read", "bincode2", "1,000 records in the standard format of version 2", Input::bytes(bincode2::serde::encode_to_vec(records(), bincode2::config::standard()).unwrap()), |i, t, out| {
            let r = t.time(i, |i| bincode2::serde::decode_from_slice::<Vec<Record>, _>(&i.b, bincode2::config::standard()).unwrap().0);
            out.bytes(&bincode2::serde::encode_to_vec(r, bincode2::config::standard()).unwrap())
        }),
        bench("bincode.write", "bincode2", "1,000 records in the standard format of version 2", Input::bytes(bincode2::serde::encode_to_vec(records(), bincode2::config::standard()).unwrap()), |i, t, out| {
            let v: Vec<Record> = bincode2::serde::decode_from_slice(&i.b, bincode2::config::standard()).unwrap().0;
            out.bytes(&t.time(&v, |v| bincode2::serde::encode_to_vec(v, bincode2::config::standard()).unwrap()))
        }),
        bench("bincode.postcard", "postcard", "Write 1,000 records", Input::bytes(bincode2::serde::encode_to_vec(records(), bincode2::config::standard()).unwrap()), |i, t, out| {
            let v: Vec<Record> = bincode2::serde::decode_from_slice(&i.b, bincode2::config::standard()).unwrap().0;
            out.bytes(&t.time(&v, |v| postcard::to_allocvec(v).unwrap()))
        }),
        bench("cesu8.encode", "cesu8", "64 KiB in many scripts", Input::text(mixed(1 << 16)), |i, t, out| out.bytes(&t.time(i, |i| cesu8::to_java_cesu8(&i.s).into_owned()))),
        bench("cesu8.decode", "cesu8", "64 KiB in many scripts", Input::bytes(cesu8::to_java_cesu8(&mixed(1 << 16)).into_owned()), |i, t, out| out.text(&t.time(i, |i| cesu8::from_java_cesu8(&i.b).unwrap().into_owned()))),
        bench("css.tokenize", "cssparser", "600 rules, 100 KiB", Input::text(sheet()), |i, t, out| {
            out.num(t.time(i, |i| value(&mut cssparser::Parser::new(&mut cssparser::ParserInput::new(&i.s))).len()) as u64)
        }),
        bench("css.parse", "cssparser", "600 rules, 100 KiB", Input::text(sheet()), |i, t, out| {
            let (rules, declarations) = t.time(i, |i| {
                let mut input = cssparser::ParserInput::new(&i.s);
                let all: Vec<Item> = cssparser::StyleSheetParser::new(&mut cssparser::Parser::new(&mut input), &mut Sheet).flatten().collect();
                count(&all)
            });
            out.nums([rules, declarations])
        }),
        bench("graphql.parse", "graphql-parser", "150 queries, 30 KiB", Input::text(query()), |i, t, out| {
            out.text(&t.time(i, |i| graphql_parser::parse_query::<String>(&i.s).unwrap()).to_string())
        }),
        bench("graphql.print", "graphql-parser", "150 queries, 30 KiB", Input::text(query()), |i, t, out| {
            let d = graphql_parser::parse_query::<String>(&i.s).unwrap();
            out.text(&t.time(&d, |d| d.to_string()))
        }),
        bench("html_parser.parse", "html5ever", "A page of 40 KiB", Input::text(page()), |i, t, out| {
            use html5ever::tendril::TendrilSink;
            out.bytes(&html(t.time(i, |i| html5ever::parse_document(markup5ever_rcdom::RcDom::default(), Default::default()).one(i.s.as_str()))))
        }),
        bench("selectors.select", "scraper", "Four selectors on a page of 40 KiB", Input::text(page()), |i, t, out| {
            let page = scraper::Html::parse_document(&i.s);
            out.texts(t.time(&page, |page| [".note > p b", "table.t1 td:nth-child(2)", "a[href*='?a']:not(.x)", "h2 ~ div:last-of-type, li + li"].iter().flat_map(|s| {
                page.root_element().select(&scraper::Selector::parse(s).unwrap()).map(|e| e.value().name().to_string()).collect::<Vec<_>>()
            }).collect::<Vec<_>>()))
        }),
        bench("json_patch.apply", "json-patch", "600 changes to 200 records", Input::texts(vec![orders(200).to_string(), changes(200).to_string()]), |i, t, out| {
            let (v, p): (Value, json_patch::Patch) = (serde_json::from_str(&i.ss[0]).unwrap(), serde_json::from_str(&i.ss[1]).unwrap());
            out.text(&t.time(&(v, p), |(v, p)| { let mut v = v.clone(); json_patch::patch(&mut v, p).unwrap(); v }).to_string())
        }),
        bench("json_patch.merge", "json-patch", "One object of 200 members onto another", Input::nums(numbers(400, 500)), |i, t, out| {
            let make = |xs: &[u64]| -> Value { xs.iter().map(|x| (format!("k{x}"), if x % 5 == 0 { Value::Null } else { serde_json::json!({"a": x, "b": [x]}) })).collect::<serde_json::Map<_, _>>().into() };
            let (a, b) = (make(&i.xs[..200]), make(&i.xs[200..]));
            let r = t.time(&(a, b), |(a, b)| { let mut a = a.clone(); json_patch::merge(&mut a, b); a });
            let mut lines: Vec<String> = r.as_object().unwrap().iter().map(|(k, v)| format!("{k}={v}")).collect();
            lines.sort();
            out.texts(lines)
        }),
        bench("public_suffix.parse", "publicsuffix", "1,700 rules", Input::text(suffixes()), |i, t, out| {
            use publicsuffix::Psl;
            let list: publicsuffix::List = t.time(i, |i| i.s.parse().unwrap());
            out.bytes(list.domain(b"a.b.co.jp").unwrap().as_bytes())
        }),
        bench("public_suffix.domain", "publicsuffix", "1,000 names", Input { s: suffixes(), ss: hosts(), ..Input::default() }, |i, t, out| {
            use publicsuffix::Psl;
            let list: publicsuffix::List = i.s.parse().unwrap();
            out.texts(t.time(&(list, i), |(list, i)| i.ss.iter().map(|h| list.domain(h.as_bytes()).map_or("-", |d| std::str::from_utf8(d.as_bytes()).unwrap())).collect::<Vec<_>>()))
        }),
        bench("resolv_conf.parse", "resolv-conf", "One file of 12 lines", Input::bytes("# made by hand\nnameserver 192.0.2.1\nnameserver 2001:db8::1\nnameserver 192.0.2.7\nsearch example.com corp.example.com\nsortlist 130.155.160.0/255.255.240.0 130.155.0.0\noptions ndots:2 timeout:3 attempts:4 rotate edns0\n; end\n"), |i, t, out| {
            let c = t.time(i, |i| resolv_conf::Config::parse(&i.b).unwrap());
            out.nums([c.nameservers.len() as u64, c.ndots as u64, c.timeout as u64, c.attempts as u64]);
            out.texts(c.get_last_search_or_domain())
        }),
        bench("demangle.demangle", "rustc-demangle", "1,000 symbols, old and new", Input::texts(SYMBOLS.iter().cycle().take(1000).map(|s| s.to_string()).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| format!("{:#}", rustc_demangle::try_demangle(s).unwrap())).collect::<Vec<_>>()))
        }),
    ]
}
