//! 文字列の加工・表示・雛形
use crate::{text, Case};
use std::cmp::Ordering;

fn order(o: Ordering) -> &'static str {
    match o {
        Ordering::Less => "<",
        Ordering::Equal => "=",
        Ordering::Greater => ">",
    }
}

fn version(c: &Case) -> String {
    use version_compare::{Manifest, Part, Version};
    let mut m = Manifest::default();
    m.ignore_text = c.n & 1 == 1;
    m.max_depth = (c.n > 1).then_some(c.n / 2);
    let (Some(a), Some(b)) = (Version::from_manifest(&c.a, &m), Version::from_manifest(&c.b, &m)) else { return "error".into() };
    let found = order(a.compare(&b).ord().unwrap());
    // 数と文字の組は、本物では比べずに飛ばされる。決着の前に出会ったかどうかを印にする。
    for (x, y) in a.parts().iter().zip(b.parts()) {
        match (x, y) {
            (Part::Number(x), Part::Number(y)) if x == y => {}
            (Part::Text(x), Part::Text(y)) if x.to_lowercase() == y.to_lowercase() => {}
            (Part::Number(_), Part::Text(_)) | (Part::Text(_), Part::Number(_)) => return format!("mixed {found}"),
            _ => break,
        }
    }
    found.into()
}

fn variable(name: &str) -> Option<&'static str> {
    Some(match name {
        "A" => "x y",
        "E" => "",
        "T" => "~/$A",
        "日" => "sun",
        _ => return None,
    })
}

fn diagnostic(c: &Case) -> String {
    use annotate_snippets::{renderer::DecorStyle, Annotation, AnnotationKind, Element, Group, Level, Origin, Renderer, Snippet};
    let levels = [Level::ERROR, Level::WARNING, Level::INFO, Level::NOTE, Level::HELP];
    let (mut ss, mut xs) = (c.ss.iter(), c.xs.iter().map(|x| *x as usize));
    let renderer = if c.n & 2 == 2 { Renderer::styled() } else { Renderer::plain() }
        .decor_style(if c.n & 1 == 1 { DecorStyle::Unicode } else { DecorStyle::Ascii })
        .term_width(xs.next().unwrap());
    let mut groups: Vec<Group> = vec![];
    for op in c.a.chars() {
        let (s, x) = (ss.next().unwrap(), xs.next().unwrap());
        if op == 'g' {
            let level = levels[x].clone();
            let title = if groups.is_empty() { level.primary_title(s) } else { level.secondary_title(s) };
            let code = ss.next().unwrap();
            groups.push(Group::with_title(if code.is_empty() { title } else { title.id(code) }));
            continue;
        }
        let part: Element = match op {
            'n' => levels[x].clone().message(s).into(),
            '@' => Origin::path(s).line(x).char_column(xs.next().unwrap()).into(),
            _ => {
                let mut code: Snippet<Annotation> = Snippet::source(s).line_start(x).fold(xs.next().unwrap() == 0);
                let path = ss.next().unwrap();
                if !path.is_empty() {
                    code = code.path(path);
                }
                for _ in 0..xs.next().unwrap() {
                    let (from, to) = (xs.next().unwrap(), xs.next().unwrap());
                    let kind = [AnnotationKind::Primary, AnnotationKind::Context, AnnotationKind::Visible][xs.next().unwrap()];
                    let label = ss.next().unwrap();
                    let mark = kind.span(from..to);
                    code = code.annotation(if label.is_empty() { mark } else { mark.label(label) });
                }
                code.into()
            }
        };
        let group = groups.pop().unwrap();
        groups.push(group.element(part));
    }
    text(&renderer.render(&groups))
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "natord" => format!("{}{}", order(natord::compare(&c.a, &c.b)), order(natord::compare_ignore_case(&c.a, &c.b))),
        "version" => version(c),
        "wildmatch" => {
            use wildmatch::WildMatchPattern as P;
            match c.n {
                0 => P::<'*', '?'>::new(&c.a).matches(&c.b),
                1 => P::<'*', '?'>::new_case_insensitive(&c.a).matches(&c.b),
                2 => P::<'%', '_'>::new(&c.a).matches(&c.b),
                _ => P::<'%', '_'>::new_case_insensitive(&c.a).matches(&c.b),
            }
            .to_string()
        }
        "unescaper" => {
            let strict = match unescaper::unescape(&c.a) {
                Ok(s) => text(&s),
                Err(unescaper::Error::IncompleteStr(_)) => "incomplete".into(),
                Err(_) => "invalid".into(),
            };
            strict + &text(&unescaper::unescape_lossy(&c.a))
        }
        "shellexpand" => {
            let home = || (c.n != 0).then_some("/home/$A");
            let strict = match shellexpand::full_with_context(&c.a, home, |name| variable(name).map(Some).ok_or(())) {
                Ok(s) => text(&s),
                Err(e) => format!("unset {}", text(&e.var_name)),
            };
            strict + &text(&shellexpand::full_with_context_no_errors(&c.a, home, variable)) + &text(&shellexpand::tilde_with_context(&c.a, home))
        }
        "slug" => text(&slug::slugify(&c.a)) + &text(&deunicode::deunicode_with_tofu(&c.a, &c.b)),
        "deunicode" => c.xs.iter().map(|&x| text(char::from_u32(x as u32).and_then(deunicode::deunicode_char).unwrap_or("-"))).collect(),
        "inflector.plural" => text(&inflector::string::pluralize::to_plural(&c.a)),
        "inflector.singular" => text(&inflector::string::singularize::to_singular(&c.a)),
        "inflector" => {
            use inflector::Inflector;
            [c.a.to_table_case(), c.a.to_class_case(), c.a.to_foreign_key(), c.a.to_sentence_case()].iter().map(|s| text(s)).collect::<String>()
                + &inflector::numbers::ordinalize::ordinalize(&c.n.to_string())
        }
        "num_format" => {
            use num_format::{Locale, ToFormattedString};
            match Locale::from_name(&c.a) {
                Ok(l) => text(&(c.xs[0] as i64).to_formatted_string(&l)) + &text(&c.xs[0].to_formatted_string(&l)) + &text(l.decimal()),
                Err(_) => "none".into(),
            }
        }
        "pretty_hex" => {
            let flag = |k: usize| c.n >> k & 1 == 1;
            let mut o = pretty_hex::HexConfig::default();
            (o.title, o.ascii, o.autoskip) = (flag(0), flag(1), flag(2));
            (o.width, o.chunk, o.group) = (c.xs[0] as usize, c.xs[1] as usize, c.xs[2] as usize);
            if flag(3) { o.max_bytes = c.xs[3] as usize }
            o.display_offset = c.xs[4] as usize;
            text(&pretty_hex::config_hex(&c.p, o)) + &text(&pretty_hex::simple_hex(&c.p))
        }
        "tree" => text(&tree(c, &mut 0).to_string()),
        "roff" => text(&page(c)),
        "linkify" => {
            use linkify::{LinkFinder, LinkKind};
            let flag = |k: usize| c.n >> k & 1 == 0;
            let kinds: Vec<LinkKind> = flag(0).then_some(LinkKind::Url).into_iter().chain(flag(1).then_some(LinkKind::Email)).collect();
            let mut f = LinkFinder::new();
            f.kinds(&kinds).url_must_have_scheme(flag(2)).email_domain_must_have_dot(flag(3)).url_can_be_iri(flag(4));
            f.links(&c.a).map(|l| format!("{}-{}{} ", l.start(), l.end(), if *l.kind() == LinkKind::Url { "u" } else { "e" })).collect()
        }
        "caseless" => {
            use caseless::*;
            text(&default_case_fold_str(&c.a))
                + &format!("{} {} {}", default_caseless_match_str(&c.a, &c.b), canonical_caseless_match_str(&c.a, &c.b), compatibility_caseless_match_str(&c.a, &c.b))
        }
        "security" => {
            use unicode_security::{MixedScript, RestrictionLevelDetection};
            let skeleton = |s: &str| unicode_security::skeleton(s).collect::<String>();
            let all = c.a.as_str().resolve_script_set();
            let level = format!("{:?}", c.a.as_str().detect_restriction_level()).replace("ASCIIOnly", "Ascii");
            let mut own: Vec<String> = if all.is_all() { vec![] } else { all.base.iter().map(|s| format!(" {}", s.short_name())).collect() };
            own.sort();
            text(&skeleton(&c.a)) + &format!("{} {}{}{}{} Level.{level}{}", skeleton(&c.a) == skeleton(&c.b), !c.a.as_str().is_single_script(), all.hanb, all.jpan, all.kore, own.concat())
        }
        "security.chars" => {
            use unicode_security::GeneralSecurityProfile;
            c.xs.iter().filter_map(|&x| char::from_u32(x as u32)).map(|x| {
                let kind = x.identifier_type().map_or("-".into(), |t| format!("IdentifierType.{t:?}").replace('_', "").replace("NFKC", "Nfkc").replace("XID", "Xid"));
                format!("{kind}{}{} ", x.identifier_allowed(), unicode_security::is_potential_mixed_script_confusable_char(x))
            }).collect()
        }
        "stemmer" => {
            use rust_stemmers::Algorithm::*;
            let language = [Danish, English, French, German, Italian, Norwegian, Portuguese, Russian, Spanish, Swedish][c.n as usize];
            c.ss.iter().map(|w| text(&rust_stemmers::Stemmer::create(language).stem(w))).collect()
        }
        "tinytemplate" => match tiny(c) {
            Ok(s) => text(&s),
            Err(tinytemplate::error::Error::ParseError { .. }) => "syntax".into(),
            Err(_) => "error".into(),
        },
        "handlebars" => hands(c),
        "pretty" => pretty_text(c),
        "diagnostic" => diagnostic(c),
        _ => return None,
    })
}

struct Marked(String);
impl pretty::Render for Marked {
    type Error = std::fmt::Error;
    fn write_str(&mut self, s: &str) -> Result<usize, Self::Error> {
        self.0.push_str(s);
        Ok(s.len())
    }
    fn fail_doc(&self) -> Self::Error {
        std::fmt::Error
    }
}
impl<'a> pretty::RenderAnnotated<'a, String> for Marked {
    fn push_annotation(&mut self, mark: &'a String) -> Result<(), Self::Error> {
        self.0 += &format!("‹{mark}:");
        Ok(())
    }
    fn pop_annotation(&mut self) -> Result<(), Self::Error> {
        self.0 += "›";
        Ok(())
    }
}

fn pretty_text(c: &Case) -> String {
    use pretty::{DocAllocator, RcAllocator, RcDoc};
    let a = &RcAllocator;
    let mut stack: Vec<RcDoc<String>> = vec![];
    for op in &c.ss {
        let (rest, kind) = (&op[1..], op.as_bytes()[0]);
        let last = if b"tlbhc".contains(&kind) { RcDoc::nil() } else { stack.pop().unwrap() };
        let doc: RcDoc<String> = match kind {
            b't' => a.text(rest.to_string()).into_doc(),
            b'l' => RcDoc::line(),
            b'b' => RcDoc::line_(),
            b'h' => RcDoc::hardline(),
            b'g' => last.group(),
            b'n' => last.nest(rest.parse().unwrap()),
            b'a' => pretty::DocBuilder(a, last.into()).align().into_doc(),
            b'm' => last.annotate(rest.to_string()),
            b'e' => stack.pop().unwrap().flat_alt(last),
            b'y' => stack.pop().unwrap().union(last),
            b'j' => RcDoc::intersperse(stack.split_off(stack.len() - rest.parse::<usize>().unwrap()), last),
            _ => RcDoc::concat(stack.split_off(stack.len() - rest.parse::<usize>().unwrap())),
        };
        stack.push(doc);
    }
    let mut out = Marked(String::new());
    stack.pop().unwrap().render_raw(c.n, &mut out).unwrap();
    text(&out.0)
}

fn hands(c: &Case) -> String {
    let mut h = handlebars::Handlebars::new();
    if c.n & 1 == 1 {
        h.register_escape_fn(handlebars::no_escape);
    }
    h.set_strict_mode(c.n & 2 == 2);
    handlebars::handlebars_helper!(up: |v: Json| match v { serde_json::Value::String(s) => s.to_ascii_uppercase(), _ => String::new() });
    h.register_helper("up", Box::new(up));
    for pair in c.ss.chunks(2) {
        if h.register_template_string(&pair[0], &pair[1]).is_err() {
            return "syntax".into();
        }
    }
    match h.render(&c.ss[0], &serde_json::from_str::<serde_json::Value>(&c.a).unwrap()) {
        Ok(s) => text(&s),
        Err(_) => "error".into(),
    }
}

fn tiny(c: &Case) -> tinytemplate::error::Result<String> {
    let mut t = tinytemplate::TinyTemplate::new();
    t.add_template("main", &c.a)?;
    t.add_template("row", &c.b)?;
    if c.n != 0 {
        t.add_formatter("up", |v, out| {
            out.push_str(&v.as_str().ok_or_else(|| tinytemplate::error::Error::GenericError { msg: String::new() })?.to_ascii_uppercase());
            Ok(())
        });
    }
    t.render("main", &serde_json::from_str::<serde_json::Value>(&c.ss[0]).unwrap())
}

fn tree(c: &Case, at: &mut usize) -> termtree::Tree<String> {
    let depth = c.xs[*at];
    let mut t = termtree::Tree::new(c.ss[*at].clone()).with_multiline(c.ss[*at].contains('\n'));
    *at += 1;
    while *at < c.xs.len() && c.xs[*at] > depth {
        t.push(tree(c, at));
    }
    t
}

fn page(c: &Case) -> String {
    use roff::{bold, italic, line_break, roman, Roff};
    let mut r = Roff::new();
    let mut line = vec![];
    for (kind, s) in c.xs.iter().zip(&c.ss) {
        match kind {
            0 => line.push(roman(s)),
            1 => line.push(bold(s)),
            2 => line.push(italic(s)),
            3 => line.push(line_break()),
            4 => { r.text(std::mem::take(&mut line)); }
            _ => { r.control("SH", [s.as_str(), "x"]); }
        }
    }
    r.text(line);
    r.render()
}
