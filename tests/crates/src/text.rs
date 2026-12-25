//! tests/crates/oracle_text.blood と対になる。
use crate::{text, Case};
use std::fmt::Write;

fn prepared(r: Result<std::borrow::Cow<str>, stringprep::Error>) -> String {
    match r.map_err(|e| format!("{e:?}")) {
        Ok(s) => text(&s),
        // 理由は公開されていないので、Debug の書式から読む。
        Err(e) if e.contains("ProhibitedCharacter") => {
            let quoted = &e[e.find('\'').unwrap() + 1..e.rfind('\'').unwrap()];
            let c = match quoted.strip_prefix('\\') {
                None => quoted.chars().next().unwrap() as u32,
                Some(hex) if hex.starts_with('u') => u32::from_str_radix(&hex[2..hex.len() - 1], 16).unwrap(),
                Some("n") => 10,
                Some("r") => 13,
                Some("t") => 9,
                Some("0") => 0,
                Some(c) => c.chars().next().unwrap() as u32,
            };
            format!("character {c}")
        }
        Err(e) if e.contains("Bidirectional") => "direction".into(),
        Err(e) if e.contains("Combining") => "mark".into(),
        Err(_) => "empty".into(),
    }
}

pub fn run(c: &Case) -> Option<String> {
    let mut out = String::new();
    match c.op.as_str() {
        "ucd" => {
            use icu_properties::{props::GeneralCategory, CodePointMapData};
            use unicode_script::UnicodeScript;
            for ch in c.a.chars() {
                let mut names: Vec<_> = ch.script_extension().iter().map(|s| s.full_name()).collect();
                names.sort();
                let s = ch.script();
                let code = icu_properties::PropertyNamesShort::<GeneralCategory>::new().get(CodePointMapData::<GeneralCategory>::new().get(ch)).unwrap();
                write!(out, "{code} {} {} {} {} {};", s.full_name(), s.short_name(), unicode_ident::is_xid_start(ch), unicode_ident::is_xid_continue(ch), names.join(",")).unwrap();
            }
        }
        "stringprep.sasl" => out = prepared(stringprep::saslprep(&c.a)),
        "stringprep.name" => out = prepared(stringprep::nameprep(&c.a)),
        "stringprep.node" => out = prepared(stringprep::nodeprep(&c.a)),
        "stringprep.resource" => out = prepared(stringprep::resourceprep(&c.a)),
        "stringprep.x520" => out = prepared(stringprep::x520prep(&c.a, c.n == 1)),
        "truncate" => {
            use unicode_truncate::{Alignment::*, UnicodeTruncateStr};
            for s in [c.a.unicode_truncate(c.n).0, c.a.unicode_truncate_start(c.n).0, c.a.unicode_truncate_centered(c.n).0] { out += &text(s) }
            for align in [Left, Center, Right] { out += &text(&c.a.unicode_pad(c.n, align, true)) }
        }
        _ => return None,
    }
    Some(out)
}
