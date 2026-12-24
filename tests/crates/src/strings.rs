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
        _ => return None,
    })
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
