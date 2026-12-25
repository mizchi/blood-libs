use crate::{row, text, Case};
use unic_langid::LanguageIdentifier;

// Rust 版は、数字で始まらない 4 文字や、数字に続く記号も異形の名として受け入れる。
fn is_loose(tag: &LanguageIdentifier) -> bool {
    tag.variants().any(|v| {
        let b = v.as_str().as_bytes();
        b.len() == 4 && !(b[0].is_ascii_digit() && b.iter().all(u8::is_ascii_alphanumeric))
    })
}

pub fn langid(c: &Case) -> String {
    let (mut out, mut read) = (String::new(), vec![]);
    for s in &c.ss {
        match s.parse::<LanguageIdentifier>() {
            Ok(tag) if is_loose(&tag) => out += "subtag\n",
            Ok(tag) => {
                let (mut long, mut short) = (tag.clone(), tag.clone());
                long.maximize();
                // これより短くできないとき、Rust 版は元のまま返す。UTS 35 に従い、補ったものと比べる。
                if !short.minimize() {
                    short.maximize();
                }
                out += &format!("{tag} {long} {short}\n");
                read.push(tag);
            }
            Err(e) => out += if format!("{e:?}").contains("InvalidLanguage") { "language\n" } else { "subtag\n" },
        }
    }
    for x in &read {
        for y in &read {
            out += &row([(x == y) as u64, x.matches(y, true, false) as u64]);
        }
    }
    text(&out)
}
