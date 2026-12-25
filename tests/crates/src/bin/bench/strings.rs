//! bench/strings.blood と対になる。
use crate::*;
use std::fmt::Write;

fn pages() -> String {
    let mut dice = Dice::new(20);
    prose(1 << 16).split(". ").map(|s| match dice.below(6) {
        0 => format!("{s} (see https://example.com/{}/{}?q={}#top). ", dice.pick(WORDS), dice.pick(WORDS), dice.below(1000)),
        1 => format!("{s} http://www.example.org. "),
        2 => format!("{s} {}.{}@mail.example.com, ", dice.pick(WORDS), dice.pick(WORDS)),
        _ => format!("{s}. "),
    }).collect()
}

/// 200 行の表になる JSON。
fn rows() -> String {
    let mut dice = Dice::new(21);
    let rows: Vec<_> = (0..200).map(|k| serde_json::json!({"id": k, "name": format!("{} <{}>", dice.pick(WORDS), dice.pick(WORDS)), "price": dice.below(900), "sold": dice.below(3) == 0})).collect();
    serde_json::json!({"rows": rows, "title": "A & B"}).to_string()
}

/// 入れ子の呼び出し。
fn calls(depth: usize, dice: &mut Dice, out: &mut Vec<String>) {
    if depth == 0 || dice.below(4) == 0 {
        out.push(format!("t{}", dice.pick(WORDS)));
        return;
    }
    out.push(format!("t{}(", dice.pick(WORDS)));
    out.push("b".into());
    let count = 2 + dice.below(4);
    for k in 0..count {
        calls(depth - 1, dice, out);
        if k + 1 < count { out.extend(["t,".into(), "l".into(), "c3".into()]) }
    }
    out.push(format!("c{}", count + 1));
    out.extend(["n4".into(), "b".into(), "t)".into(), "c4".into(), "g".into()]);
}

fn document(ops: &[String]) -> pretty::RcDoc<'_, ()> {
    use pretty::RcDoc;
    let mut stack: Vec<RcDoc<()>> = vec![];
    for op in ops {
        let rest = &op[1..];
        let doc = match op.as_bytes()[0] {
            b't' => RcDoc::text(rest),
            b'l' => RcDoc::line(),
            b'b' => RcDoc::line_(),
            b'g' => stack.pop().unwrap().group(),
            b'n' => stack.pop().unwrap().nest(rest.parse().unwrap()),
            _ => RcDoc::concat(stack.split_off(stack.len() - rest.parse::<usize>().unwrap())),
        };
        stack.push(doc);
    }
    stack.pop().unwrap()
}

fn grown(xs: &[u64], ss: &[String], at: &mut usize) -> termtree::Tree<String> {
    let depth = xs[*at];
    let mut t = termtree::Tree::new(ss[*at].clone());
    *at += 1;
    while *at < xs.len() && xs[*at] > depth { t.push(grown(xs, ss, at)); }
    t
}

const TINY: &str = "<h1>{title}</h1>\n<table>\n{{ for row in rows }}<tr><td>{row.id}</td><td>{row.name}</td>{{ if row.sold }}<td>sold</td>{{ else }}<td>{row.price}</td>{{ endif }}</tr>\n{{ endfor }}</table>\n";
const HANDS: &str = "<h1>{{title}}</h1>\n<table>\n{{#each rows}}<tr><td>{{id}}</td><td>{{name}}</td>{{#if sold}}<td>sold</td>{{else}}<td>{{price}}</td>{{/if}}</tr>\n{{/each}}</table>\n";

pub fn all() -> Vec<Bench> {
    vec![
        bench("natord.sort", "natord", "Sort 1,000 file names", Input::texts(numbers(1000, 5000).iter().map(|x| format!("{}-{:03}/image{x}.png", WORDS[*x as usize % 5], x % 40)).collect()), |i, t, out| {
            let r = t.time(i, |i| { let mut all: Vec<&str> = i.ss.iter().map(|s| s.as_str()).collect(); all.sort_by(|a, b| natord::compare(a, b)); all });
            out.texts(r)
        }),
        bench("version.compare", "version-compare", "1,000 pairs", Input::texts(numbers(2000, 4000).iter().map(|x| format!("{}.{}.{}{}", x % 3, x % 40, x / 40, ["", "-beta", "-rc.1", ""][*x as usize % 4])).collect()), |i, t, out| {
            out.num(t.time(i, |i| i.ss.chunks(2).fold(0, |s, p| mix(s, match version_compare::compare(&p[0], &p[1]).unwrap() {
                version_compare::Cmp::Lt => 0, version_compare::Cmp::Eq => 1, _ => 2,
            }))))
        }),
        bench("wildmatch.matches", "wildmatch", "Two patterns against 1,000 names", Input::texts(names(1000)), |i, t, out| {
            out.num(t.time(i, |i| ["*er*o?*", "*-*-*e*r"].iter().map(|p| { let p = wildmatch::WildMatch::new(p); i.ss.iter().filter(|s| p.matches(s)).count() }).sum::<usize>() as u64))
        }),
        bench("unescaper.unescape", "unescaper", "64 KiB with an escape in most sentences", Input::text(mixed(1 << 16).replace('?', "\\u{3f}").replace(".\n", "\\n").replace(',', "\\x2c")), |i, t, out| {
            out.text(&t.time(i, |i| unescaper::unescape(&i.s).unwrap()))
        }),
        bench("shellexpand.expand", "shellexpand", "500 paths", Input::texts(names(500).iter().map(|s| format!("~/$NAME/{}/${{NAME}}.txt", s.replace(' ', "/"))).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| shellexpand::full_with_context(s, || Some("/home/someone"), |name| -> Result<_, ()> { Ok((name == "NAME").then_some("value")) }).unwrap().into_owned()).collect::<Vec<_>>()))
        }),
        bench("slug.slugify", "slug", "Titles in many scripts, 32 KiB in all", Input::texts(mixed(1 << 15).split(". ").map(String::from).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(slug::slugify).collect::<Vec<_>>()))
        }),
        bench("deunicode.ascii", "deunicode", "64 KiB in many scripts", Input::text(mixed(1 << 16).replace('\n', " ")), |i, t, out| out.text(&t.time(i, |i| deunicode::deunicode_with_tofu(&i.s, "?")))),
        bench("inflector.plural", "Inflector", "1,000 words", Input::texts(WORDS[20..].iter().filter(|w| w.is_ascii() && !w.contains('-')).cycle().take(1000).map(|w| w.to_string()).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| inflector::string::pluralize::to_plural(s)).collect::<Vec<_>>()))
        }),
        bench("inflector.table_case", "Inflector", "1,000 names", Input::texts(names(1000)), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| inflector::cases::tablecase::to_table_case(s)).collect::<Vec<_>>()))
        }),
        bench("num_format.integer", "num-format", "2,000 numbers", Input::nums(numbers(2000, 1 << 31)), |i, t, out| {
            use num_format::{Locale, ToFormattedString};
            out.texts(t.time(i, |i| i.xs.iter().map(|x| (*x as i64 * 1000 - 9).to_formatted_string(&Locale::de)).collect::<Vec<_>>()))
        }),
        bench("pretty_hex.dump", "pretty-hex", "16 KiB", Input::bytes(noise(1 << 14)), |i, t, out| out.text(&t.time(i, |i| pretty_hex::pretty_hex(&i.b)))),
        bench("tree.show", "termtree", "1,000 nodes", Input { ss: names(1000), xs: { let mut at = 0; numbers(1000, 100).iter().enumerate().map(|(k, x)| { at = if k == 0 { 0 } else { (x % 4 * (at + 1)).div_ceil(3).clamp(1, 12) }; at }).collect() }, ..Input::default() }, |i, t, out| {
            let tree = grown(&i.xs, &i.ss, &mut 0);
            out.text(&t.time(&tree, |tree| tree.to_string()))
        }),
        bench("roff.render", "roff", "2,000 pieces of text", Input::texts(prose(1 << 15).split(' ').take(2000).map(String::from).collect()), |i, t, out| {
            out.text(&t.time(i, |i| {
                let mut r = roff::Roff::new();
                r.control("TH", ["TOOL", "1"]);
                for line in i.ss.chunks(20) { r.text(line.iter().enumerate().map(|(k, s)| match k % 5 { 0 => roff::bold(s), 1 => roff::italic(s), _ => roff::roman(s) }).collect::<Vec<_>>()); }
                r.render()
            }))
        }),
        bench("linkify.links", "linkify", "70 KiB of text with 300 links", Input::text(pages()), |i, t, out| {
            out.nums(t.time(i, |i| linkify::LinkFinder::new().links(&i.s).map(|l| (l.start() as u64, l.end() as u64)).collect::<Vec<_>>()).into_iter().flat_map(|(a, b)| [a, b]))
        }),
        bench("caseless.fold", "caseless", "64 KiB in many scripts", Input::text(mixed(1 << 16)), |i, t, out| out.text(&t.time(i, |i| caseless::default_case_fold_str(&i.s)))),
        bench("caseless.compatibility", "caseless", "Compare 8 KiB with its upper case", Input::text(mixed(1 << 13)).upper(), |i, t, out| {
            out.num(t.time(i, |i| caseless::compatibility_caseless_match_str(&i.s, &i.ss[0])) as u64)
        }),
        bench("security.skeleton", "unicode-security", "32 KiB in many scripts", Input::text(mixed(1 << 15)), |i, t, out| out.text(&t.time(i, |i| unicode_security::skeleton(&i.s).collect::<String>()))),
        bench("security.level", "unicode-security", "500 names", Input::texts(["abc", "café", "привет", "日本語かな", "pаypal", "한국어", "Ελλάδα", "a_b1"].iter().cycle().take(500).map(|s| s.to_string()).collect()), |i, t, out| {
            use unicode_security::RestrictionLevelDetection;
            out.nums(t.time(i, |i| i.ss.iter().map(|s| s.as_str().detect_restriction_level() as u64).collect::<Vec<_>>()))
        }),
        bench("stemmer.english", "rust-stemmers", "5,000 words", Input::texts(prose(1 << 15).to_lowercase().split([' ', ',', '.', '?', '\n']).filter(|s| !s.is_empty()).take(5000).map(String::from).collect()), |i, t, out| {
            out.texts(t.time(i, |i| { let e = rust_stemmers::Stemmer::create(rust_stemmers::Algorithm::English); i.ss.iter().map(|w| e.stem(w).into_owned()).collect::<Vec<_>>() }))
        }),
        bench("tinytemplate.render", "tinytemplate", "A table of 200 rows", Input::texts(vec![TINY.into(), rows()]), |i, t, out| {
            let mut all = tinytemplate::TinyTemplate::new();
            all.add_template("main", &i.ss[0]).unwrap();
            let data: serde_json::Value = serde_json::from_str(&i.ss[1]).unwrap();
            out.text(&t.time(&(all, data), |(all, data)| all.render("main", data).unwrap()))
        }),
        bench("handlebars.render", "handlebars", "A table of 200 rows", Input::texts(vec![HANDS.into(), rows()]), |i, t, out| {
            let mut all = handlebars::Handlebars::new();
            all.register_template_string("main", &i.ss[0]).unwrap();
            let data: serde_json::Value = serde_json::from_str(&i.ss[1]).unwrap();
            out.text(&t.time(&(all, data), |(all, data)| all.render("main", data).unwrap()))
        }),
        bench("pretty.render", "pretty", "Nested calls, 100 columns", Input::texts({
            let (mut ops, mut dice) = (vec![], Dice::new(23));
            for _ in 0..40 { calls(6, &mut dice, &mut ops); ops.push("l".into()) }
            ops.push("c80".into());
            ops
        }), |i, t, out| {
            let doc = document(&i.ss);
            out.text(&t.time(&doc, |doc| { let mut s = String::new(); write!(s, "{}", doc.pretty(100)).unwrap(); s }))
        }),
        bench("diagnostic.render", "annotate-snippets", "One error with 3 labels in 40 lines", Input::text((0..40).map(|k| format!("    let {} = call({k});\n", WORDS[20 + k % 12])).collect::<String>()), |i, t, out| {
            use annotate_snippets::{AnnotationKind, Level, Renderer, Snippet};
            out.text(&t.time(i, |i| {
                let code = Snippet::source(&i.s).line_start(1).fold(true).path("src/main.rs")
                    .annotation(AnnotationKind::Primary.span(8..15).label("defined here"))
                    .annotation(AnnotationKind::Context.span(18..22).label("called here"))
                    .annotation(AnnotationKind::Context.span(300..304).label("and here"));
                Renderer::plain().render(&[Level::ERROR.primary_title("the value is never used").id("E0001").element(code)])
            }))
        }),
    ]
}
