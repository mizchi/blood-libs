//! 画像・音声・文書・そのほかのファイル形式
use crate::crypto::bytes;
use crate::{text, Case};
use std::io::Cursor;

fn or_error<E>(r: Result<String, E>) -> String {
    r.unwrap_or("error".into())
}

fn y4m(c: &Case) -> Result<String, y4m::Error> {
    let mut d = y4m::Decoder::new_with_limits(&c.p[..], y4m::Limits { bytes: 1000000 })?;
    let mut out = Vec::new();
    let mut e = y4m::encode(d.get_width(), d.get_height(), d.get_framerate()).with_pixel_aspect(d.get_pixel_aspect()).with_colorspace(d.get_colorspace());
    for f in d.get_raw_params().split(|&b| b == b' ').filter(|f| f.first() == Some(&b'X')) {
        e = e.append_vendor_extension(y4m::VendorExtensionString::new(f[1..].to_vec())?);
    }
    let mut e = e.write_header(&mut out)?;
    // 1 バイトも残っていないときだけを終わりとみなす。本物はフレームの前で切れても終わりとして返す。
    let head = c.p.iter().position(|&b| b == b'\n').unwrap() + 1;
    let mut left = c.p.len() - head;
    while left > 0 {
        let frame = d.read_frame()?;
        left -= 6 + frame.get_raw_params().map_or(0, |p| p.len() + 1) + frame.get_y_plane().len() + 2 * frame.get_u_plane().len();
        e.write_frame(&frame)?;
    }
    drop(e);
    Ok(bytes(&out))
}

fn ogg(c: &Case) -> Result<String, ogg::OggReadError> {
    let mut r = ogg::PacketReader::new(Cursor::new(&c.p));
    let mut out = String::new();
    while let Some(p) = r.read_packet()? {
        let position = if p.last_in_page() { p.absgp_page().to_string() } else { "-".into() };
        out += &format!("{} {} {} {position}{}", p.stream_serial(), p.first_in_stream(), p.last_in_stream(), bytes(&p.data));
    }
    // 見出しの途中で切れたページを、本物は黙って終わりとみなす。
    match c.p.windows(4).rposition(|w| w == b"OggS") {
        Some(at) if c.p.len() - at < 27 => Err(ogg::OggReadError::InvalidData),
        _ => Ok(out),
    }
}

fn ogg_write(c: &Case) -> String {
    use ogg::PacketWriteEndInfo::*;
    let mut w = ogg::PacketWriter::new(Vec::new());
    for (i, x) in c.xs.chunks(4).enumerate() {
        let data: Vec<u8> = (0..x[1]).map(|k| (i as u64 + k) as u8).collect();
        w.write_packet(data, x[0] as u32, [NormalPacket, EndPage, EndStream][x[3] as usize], x[2]).unwrap();
    }
    bytes(&w.into_inner())
}

/// 第 4 版の点は 1 つにまとまっているので、残す指標を選んで読み直し、段階ごとの点を出す。
fn cvss_v4(s: &str, dropped: impl Fn(&str) -> bool) -> f64 {
    let kept: Vec<&str> = s.split('/').filter(|p| !dropped(p.split(':').next().unwrap())).collect();
    kept.join("/").parse::<cvss::Cvss>().unwrap().score()
}

fn cvss(c: &Case) -> Option<String> {
    use cvss::{Cvss, Severity};
    let v: Cvss = c.a.parse().ok()?;
    // 本物は第 3 版で基本の指標が欠けていても 0 として計算するが、規格では誤り。
    if let Cvss::CvssV30(b) | Cvss::CvssV31(b) = &v {
        if [b.av.is_none(), b.ac.is_none(), b.pr.is_none(), b.ui.is_none(), b.s.is_none(), b.c.is_none(), b.i.is_none(), b.a.is_none()].contains(&true) { return None }
    }
    let local = |m: &str| ["CR", "IR", "AR"].contains(&m) || (m.starts_with('M') && m.len() > 1);
    let set = |names: &dyn Fn(&str) -> bool| c.a.split('/').any(|p| p.split_once(':').is_some_and(|(m, x)| names(m) && x != "X" && x != "ND"));
    let (version, scores) = match &v {
        Cvss::CvssV20(b) => ("V2", [b.score().value(), b.temporal_score().value(), b.environmental_score().value()]),
        Cvss::CvssV30(b) => ("V30", [b.score().value(), b.temporal_score().value(), b.environmental_score().value()]),
        Cvss::CvssV31(b) => ("V31", [b.score().value(), b.temporal_score().value(), b.environmental_score().value()]),
        _ => ("V4", [cvss_v4(&c.a, |m| m == "E" || local(m)), cvss_v4(&c.a, local), v.score()]),
    };
    let score = if version == "V4" || set(&|m| local(m) || m == "CDP" || m == "TD") { scores[2] } else if set(&|m| ["E", "RL", "RC"].contains(&m)) { scores[1] } else { scores[0] };
    let severity = match (version, &v) {
        ("V2", _) => cvss::v2::Score::new(score).severity(),
        _ => cvss::v3::Score::new(score).severity(),
    };
    let severity = match severity { Severity::None => "None", Severity::Low => "Low", Severity::Medium => "Medium", Severity::High => "High", Severity::Critical => "Critical" };
    let mut out = format!("{v} ");
    for x in scores { out += &format!("{} ", (x * 10.0).round()) }
    out += &format!("Severity.{severity} Version.{version} ");
    for m in &c.ss {
        if let Some((_, x)) = c.a.split('/').skip((version != "V2") as usize).filter_map(|p| p.split_once(':')).find(|p| p.0 == m) { out += &format!("{x} ") }
    }
    Some(out)
}

/// 本物は式を後置でしか返さないので、要る括弧だけを付けた中置に直す。
fn spdx_infix(e: &spdx::Expression) -> String {
    use spdx::expression::{ExprNode, Operator};
    let mut stack: Vec<(String, bool)> = vec![];
    for node in e.iter() {
        match node {
            ExprNode::Req(r) => stack.push((r.req.to_string(), false)),
            ExprNode::Op(op) => {
                let (y, x) = (stack.pop().unwrap(), stack.pop().unwrap());
                let wrap = |(s, or): (String, bool)| if or { format!("({s})") } else { s };
                stack.push(match op {
                    Operator::Or => (format!("{} OR {}", x.0, y.0), true),
                    Operator::And => (format!("{} AND {}", wrap(x), wrap(y)), false),
                });
            }
        }
    }
    stack.pop().unwrap().0
}

fn spdx_parse(c: &Case) -> String {
    use spdx::{error::Reason, Expression, ParseMode};
    if c.n == 1 {
        // 廃止された GNU の名前を -only に直すのは canonicalize だけなので、直してから読む。
        let read = |s: &str| Expression::parse_mode(s, ParseMode::LAX);
        return Expression::canonicalize(&c.a).and_then(|s| read(s.as_deref().unwrap_or(&c.a))).map_or("error".into(), |e| spdx_infix(&e));
    }
    match Expression::parse(&c.a) {
        Ok(e) => spdx_infix(&e),
        Err(e) => {
            let (kind, at) = match e.reason {
                Reason::Empty => return "Error.Empty".into(),
                Reason::UnknownTerm | Reason::InvalidCharacters | Reason::UnknownLicense | Reason::UnknownException => ("Unknown", e.span.start),
                Reason::Unexpected(_) | Reason::UnopenedParens => ("Unexpected", e.span.start),
                Reason::UnclosedParens => ("Unclosed", e.span.start),
                Reason::DeprecatedLicenseId => ("Deprecated", e.span.start),
                Reason::SeparatedPlus => ("Plus", e.span.end),
                Reason::GnuNoPlus | Reason::GnuPlusWithSuffix => ("Plus", e.span.start),
            };
            format!("Error.{kind} {{ at: {at} }}")
        }
    }
}

fn spdx_decide(c: &Case) -> String {
    let mut out = String::new();
    let mut accepted = vec![];
    for s in &c.ss { match spdx::Licensee::parse(s) { Ok(l) => accepted.push(l), Err(_) => out += "error " } }
    if let Ok(e) = spdx::Expression::parse(&c.a) {
        for r in e.requirements() { for l in &accepted { out += &format!("{} ", l.satisfies(&r.req)) } }
        out += &e.evaluate(|r| accepted.iter().any(|l| l.satisfies(r))).to_string();
    }
    out
}

/// serde の値をそのまま書き出すもの。整数は、本物と同じく幅を区別しない。
struct Mmdb(String);

impl<'de> serde::Deserialize<'de> for Mmdb {
    fn deserialize<D: serde::Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        struct V;
        impl<'de> serde::de::Visitor<'de> for V {
            type Value = Mmdb;
            fn expecting(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result { f.write_str("a value") }
            fn visit_bool<E>(self, x: bool) -> Result<Mmdb, E> { Ok(Mmdb(x.to_string())) }
            fn visit_i32<E>(self, x: i32) -> Result<Mmdb, E> { Ok(Mmdb(format!("i{x}"))) }
            fn visit_u64<E>(self, x: u64) -> Result<Mmdb, E> { Ok(Mmdb(x.to_string())) }
            fn visit_u128<E>(self, x: u128) -> Result<Mmdb, E> { Ok(Mmdb(format!("w{}:{}", x >> 64, x as u64))) }
            fn visit_f32<E>(self, x: f32) -> Result<Mmdb, E> { Ok(Mmdb(format!("f{}", x.to_bits()))) }
            fn visit_f64<E>(self, x: f64) -> Result<Mmdb, E> { Ok(Mmdb(format!("d{}", x.to_bits()))) }
            fn visit_str<E>(self, x: &str) -> Result<Mmdb, E> { Ok(Mmdb(text(x))) }
            fn visit_bytes<E>(self, x: &[u8]) -> Result<Mmdb, E> { Ok(Mmdb(bytes(x))) }
            fn visit_seq<A: serde::de::SeqAccess<'de>>(self, mut a: A) -> Result<Mmdb, A::Error> {
                let mut out = String::from("[");
                while let Some(Mmdb(x)) = a.next_element()? { out += &(x + ",") }
                Ok(Mmdb(out + "]"))
            }
            fn visit_map<A: serde::de::MapAccess<'de>>(self, mut a: A) -> Result<Mmdb, A::Error> {
                let mut out = String::from("{");
                while let Some((k, Mmdb(x))) = a.next_entry::<String, Mmdb>()? { out += &format!("{}:{x},", text(&k)) }
                Ok(Mmdb(out + "}"))
            }
        }
        d.deserialize_any(V)
    }
}

fn maxminddb(c: &Case) -> Result<String, maxminddb::MaxMindDbError> {
    let db = maxminddb::Reader::from_source(&c.p[..])?;
    let show = |r: maxminddb::LookupResult<&[u8]>| -> Result<String, maxminddb::MaxMindDbError> {
        let (n, v) = (r.network()?, if r.has_data() { r.decode::<Mmdb>()? } else { None });
        Ok(format!("{}/{} {}", n.network(), n.prefix(), v.map_or(String::new(), |v| v.0)))
    };
    let mut out = text(&db.metadata().database_type);
    for s in &c.ss {
        out += &db.lookup(s.parse().unwrap()).and_then(show).unwrap_or("error".into());
        out += " ";
    }
    let six = db.metadata().ip_version == 6;
    let within: std::net::IpAddr = c.a.parse().unwrap_or(if six { "::".parse().unwrap() } else { "0.0.0.0".parse().unwrap() });
    match ipnetwork::IpNetwork::new(within, c.n as u8).map_err(|_| ()).and_then(|n| db.within(n, Default::default()).map_err(|_| ())) {
        Ok(found) => for r in found.take(200) {
            match r.and_then(show) { Ok(s) => out += &(s + " "), Err(_) => { out += "error"; break } }
        },
        Err(_) => out += "error",
    }
    Ok(out)
}

fn terminfo(c: &Case) -> Option<String> {
    use terminfo::Value;
    // 本物は、文字列の位置が表の外を指していると panic し、名前が UTF-8 かどうかを確かめない。
    let hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    let db = std::panic::catch_unwind(|| terminfo::Database::from_buffer(&c.p));
    std::panic::set_hook(hook);
    let db = db.ok()?.ok()?;
    if [db.name(), db.description()].into_iter().chain(db.aliases().iter().map(|s| &s[..])).any(|s| std::str::from_utf8(s.as_bytes()).is_err()) { return None }
    let mut out = format!("{} [{}] {}", db.name(), db.aliases().join(", "), text(db.description()));
    for name in &c.ss {
        // 本物の別名の表には、kf2 から先がない。
        let long = name.strip_prefix("kf").filter(|n| n.parse::<u8>().is_ok()).map(|n| format!("key_f{n}"));
        out += &match db.raw(long.as_ref().unwrap_or(name)) {
            Some(Value::True) => " yes".into(),
            Some(Value::Number(n)) => format!(" {n}"),
            Some(Value::String(s)) => bytes(s),
            None => " -".into(),
        };
    }
    Some(out)
}

fn terminfo_expand(c: &Case) -> Result<String, terminfo::Error> {
    use terminfo::{expand::Parameter, Expand};
    let mut params: Vec<Parameter> = c.xs.iter().map(|&x| Parameter::Number((x as i64 - (1 << 31)) as i32)).collect();
    if !c.b.is_empty() { params[0] = c.b.as_str().into() }
    let mut out = vec![];
    c.p[..].expand(&mut out, &params, &mut Default::default())?;
    Ok(bytes(&out))
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "y4m" => or_error(y4m(c)),
        "ogg" => or_error(ogg(c)),
        "ogg.write" => ogg_write(c),
        "cvss" => cvss(c).unwrap_or("error".into()),
        "spdx" => spdx_parse(c),
        "spdx.decide" => spdx_decide(c),
        "spdx.license" => spdx::license_id(&c.a).map_or("none".into(), |l| {
            format!("{} {} {} {} {} {} {}", l.name, l.full_name, l.is_fsf_free_libre(), l.is_osi_approved(), l.is_deprecated(), l.is_copyleft(), l.is_gnu())
        }),
        "maxminddb" => or_error(maxminddb(c)),
        "terminfo" => terminfo(c).unwrap_or("error".into()),
        "terminfo.expand" => or_error(terminfo_expand(c)),
        _ => return None,
    })
}
