//! 画像・音声・文書・そのほかのファイル形式
use crate::crypto::bytes;
use crate::{text, Case};
use std::io::Cursor;

fn or_error<E>(r: Result<String, E>) -> String {
    r.unwrap_or("error".into())
}

/// panic したら、何も表示せずに None を返す。
fn quiet<T>(f: impl FnOnce() -> T + std::panic::UnwindSafe) -> Option<T> {
    let hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    let r = std::panic::catch_unwind(f);
    std::panic::set_hook(hook);
    r.ok()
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
    let db = quiet(|| terminfo::Database::from_buffer(&c.p))?.ok()?;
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

fn ixdtf_offset(o: ixdtf::records::UtcOffsetRecordOrZ) -> (String, i64) {
    let ixdtf::records::UtcOffsetRecordOrZ::Offset(o) = o else { return (" Z".into(), 0) };
    let n = o.sign() as i64 * (o.hour() as i64 * 3600 + o.minute() as i64 * 60 + o.second().unwrap_or(0) as i64);
    (if n == 0 && o.sign() == ixdtf::records::Sign::Negative { " Z".into() } else { format!(" {n}") }, n)
}

fn ixdtf_moment(c: &Case) -> Result<String, ixdtf::ParseError> {
    let utf8 = |b: &[u8]| String::from_utf8(b.to_vec()).unwrap();
    let mut tags = String::new();
    let r = ixdtf::parsers::IxdtfParser::from_str(&c.a).parse_with_annotation_handler(|a| {
        if a.key != b"u-ca" {
            tags += &format!(" {}={}", utf8(a.key), utf8(a.value));
        }
        Some(a)
    })?;
    let date = r.date.unwrap();
    let mut out = format!("{} {} {}", date.year, date.month, date.day);
    if let Some(t) = r.time {
        out += &format!(" {}:{}:{}.{}", t.hour, t.minute, t.second, t.fraction.map_or(0, |f| f.to_truncated_nanoseconds()));
    }
    let offset = r.offset.map(ixdtf_offset);
    out += offset.as_ref().map_or("", |o| &o.0);
    if let Some(z) = r.tz {
        use ixdtf::records::TimeZoneRecord::*;
        let name = match z.tz {
            Name(n) => utf8(n),
            Offset(o) => format!("{}{:02}:{:02}", if o.sign as i8 == 1 { '+' } else { '-' }, o.hour, o.minute),
            _ => unreachable!(),
        };
        out += &format!(" [{} {name}]", z.critical);
    }
    if let Some(name) = r.calendar {
        out += &format!(" calendar {}", utf8(name));
    }
    out += &tags;
    if let (Some(t), Some((_, offset)), 1678..=2261) = (r.time, offset, date.year) {
        let day = time::Date::from_calendar_date(date.year, date.month.try_into().unwrap(), date.day).unwrap();
        let seconds = day.midnight().assume_utc().unix_timestamp() + t.hour as i64 * 3600 + t.minute as i64 * 60 + t.second as i64 - offset;
        out += &format!(" at {}", seconds * 1000000000 + t.fraction.map_or(0, |f| f.to_truncated_nanoseconds()) as i64);
    }
    Ok(out)
}

fn ixdtf_time(c: &Case) -> Result<String, ixdtf::ParseError> {
    let r = ixdtf::parsers::IxdtfParser::from_str(&c.a).parse_time()?;
    let t = r.time.unwrap();
    let offset = r.offset.map_or(String::new(), |o| ixdtf_offset(o).0);
    Ok(format!(" {}:{}:{}.{}{offset}", t.hour, t.minute, t.second, t.fraction.map_or(0, |f| f.to_truncated_nanoseconds())))
}

/// 端数は最後の単位に付いたまま返るので、下の単位へ分ける。
fn ixdtf_duration(c: &Case) -> Result<String, ixdtf::ParseError> {
    use ixdtf::records::TimeDurationRecord::*;
    let d = ixdtf::parsers::IsoDurationParser::from_str(&c.a).parse()?;
    let date = d.date.unwrap_or_default();
    let (h, mut m, mut s, rest) = match d.time {
        None => (0, 0, 0, 0),
        Some(Hours { hours, fraction }) => (hours, 0, 0, fraction.map_or(0, |f| f.to_truncated_nanoseconds() as u64 * 3600)),
        Some(Minutes { hours, minutes, fraction }) => (hours, minutes, 0, fraction.map_or(0, |f| f.to_truncated_nanoseconds() as u64 * 60)),
        Some(Seconds { hours, minutes, seconds, fraction }) => (hours, minutes, seconds, fraction.map_or(0, |f| f.to_truncated_nanoseconds() as u64)),
    };
    m += rest / 60000000000;
    s += rest / 1000000000 % 60;
    let negative = d.sign == ixdtf::records::Sign::Negative;
    let mut out = format!("{negative} {} {} {} {} {h} {m} {s} {}", date.years, date.months, date.weeks, date.days, rest % 1000000000);
    if c.n == 1 {
        out += &format!(" {}", iso8601::duration(&c.a).unwrap());
    }
    Ok(out)
}

/// 本物は残った文字を捨て、週や通し番号の日があるかを確かめないので、time で暦の日付にする。
fn iso8601_moment(c: &Case) -> Option<String> {
    let (rest, date, clock) = match iso8601::parsers::parse_datetime(c.a.as_bytes()) {
        Ok((rest, d)) => (rest, d.date, Some(d.time)),
        Err(_) => iso8601::parsers::parse_date(c.a.as_bytes()).map(|(rest, d)| (rest, d, None)).ok()?,
    };
    let day = match date {
        iso8601::Date::YMD { year, month, day } => time::Date::from_calendar_date(year, (month as u8).try_into().unwrap(), day as u8),
        iso8601::Date::Week { year, ww, d } => time::Date::from_iso_week_date(year, ww as u8, time::Weekday::Monday.nth_next(d as u8 - 1)),
        iso8601::Date::Ordinal { year, ddd } => time::Date::from_ordinal_date(year, ddd as u16),
    }
    .ok()
    .filter(|_| rest.is_empty())?;
    let mut out = format!("{} {} {}", day.year(), day.month() as u8, day.day());
    if let Some(t) = clock {
        let offset = t.tz_offset_hours * 3600 + t.tz_offset_minutes * 60;
        out += &format!(" {}:{}:{}.{} {offset}", t.hour, t.minute, t.second, t.millisecond * 1000000);
    }
    Some(out)
}

fn sourcemap(c: &Case) -> Result<String, sourcemap::Error> {
    let m = match sourcemap::decode_slice(c.a.as_bytes())? {
        sourcemap::DecodedMap::Index(m) => m.flatten()?,
        sourcemap::DecodedMap::Regular(m) => m,
        _ => unreachable!(),
    };
    // 負になった位置を、本物は大きな正の数として受け取る。
    if let Some(t) = m.tokens().find(|t| [t.get_dst_col(), t.get_src_line(), t.get_src_col()].iter().any(|&n| n as i32 <= if t.has_source() { -1 } else { -2 })) {
        return Err(sourcemap::Error::BadSourceReference(t.get_src_id()));
    }
    let mut out = Vec::new();
    m.to_writer(&mut out)?;
    let mut out = String::from_utf8(out).unwrap();
    for at in c.xs.chunks(2) {
        out += " ";
        if let Some(t) = m.lookup_token(at[0] as u32, at[1] as u32) {
            out += &format!("{}:{}", t.get_dst_line(), t.get_dst_col());
            if let Some(source) = t.get_source() {
                out += &format!("={}:{} {source}", t.get_src_line(), t.get_src_col());
                out += &t.get_name().map_or(String::new(), |n| format!(" {n}"));
            }
        }
    }
    Ok(out)
}

fn sourcemap_url(c: &Case) -> Result<String, sourcemap::Error> {
    let Some(r) = sourcemap::locate_sourcemap_reference_slice(c.a.as_bytes())? else { return Ok(String::new()) };
    let mut out = r.get_url().to_string().into_bytes();
    if let Some(sourcemap::DecodedMap::Regular(m)) = r.get_embedded_sourcemap()? {
        m.to_writer(&mut out)?;
    }
    Ok(String::from_utf8(out).unwrap())
}

fn fax(c: &Case) -> Option<Vec<u8>> {
    let width = c.xs[0] as u16;
    let (mut out, mut good) = (Vec::new(), true);
    let mut row = |changes: &[u16]| {
        let mut line = vec![0; width.div_ceil(8) as usize];
        for (x, color) in fax::decoder::pels(changes, width).enumerate() {
            line[x / 8] |= ((color == fax::Color::Black) as u8) << (7 - x % 8);
        }
        out.extend(line);
        // 本物は、行の長さが幅と合うかどうかを、呼び出し側に任せる。
        good &= changes.is_sorted() && (c.op == "fax.g4" || changes.last() == Some(&width));
    };
    if c.op == "fax.g3" {
        fax::decoder::decode_g3(c.p.iter().copied(), &mut row)?;
    } else {
        let mut d = fax::decoder::Group4Decoder::new(c.p.iter().copied().map(Ok::<u8, ()>), width).ok()?;
        for _ in 0..c.n {
            if d.advance().ok()? == fax::decoder::DecodeStatus::End { break }
            row(d.transition());
        }
    }
    good.then_some(out)
}

fn tiff_value(v: &tiff::decoder::ifd::Value) -> String {
    use tiff::decoder::ifd::Value::*;
    match v {
        List(v) if matches!(v[..], [Byte(_), ..]) => bytes(&v.iter().map(|b| if let Byte(b) = b { *b } else { unreachable!() }).collect::<Vec<_>>()),
        List(v) => v.iter().map(tiff_value).collect(),
        Byte(b) => bytes(&[*b]),
        Short(n) => format!(" {n}"),
        SignedByte(n) => format!(" {n}"),
        SignedShort(n) => format!(" {n}"),
        Signed(n) => format!(" {n}"),
        SignedBig(n) => format!(" {n}"),
        Unsigned(n) | Ifd(n) => format!(" {n}"),
        UnsignedBig(n) | IfdBig(n) => format!(" {n}"),
        Float(x) => format!(" d{}", (*x as f64).to_bits()),
        Double(x) => format!(" d{}", x.to_bits()),
        Rational(a, b) => format!(" {a}/{b}"),
        SRational(a, b) => format!(" {a}/{b}"),
        Ascii(s) => text(s),
        _ => unreachable!(),
    }
}

/// 標本はファイルの中と同じ詰め方や面の分け方で返るので、1 つずつに開いて並べ直す。
fn tiff_page(d: &mut tiff::decoder::Decoder<Cursor<&Vec<u8>>>, c: &Case) -> Result<String, tiff::TiffError> {
    use tiff::{decoder::DecodingResult::*, tags::Tag, ColorType::*};
    let (width, height) = d.dimensions()?;
    let extra = d.find_tag_unsigned_vec::<u16>(Tag::ExtraSamples)?;
    let mut alpha = match extra.as_deref() {
        Some([1, ..]) => "Premultiplied",
        Some([2, ..]) => "Straight",
        _ => "None",
    };
    let (mut color, colors) = match d.colortype()? {
        Gray(_) | Multiband { .. } => ("Gray", 1),
        RGB(_) => ("Rgb", 3),
        RGBA(_) => {
            alpha = if extra.is_none() { "Premultiplied" } else { alpha };
            ("Rgb", 3)
        }
        CMYK(_) | CMYKA(_) => ("Cmyk", 4),
        _ => unreachable!(),
    };
    let kept = colors + (alpha != "None") as usize;
    let mut data = U8(Vec::new());
    let layout = d.read_image_to_buffer(&mut data)?;
    let mut bits = d.colortype()?.bit_depth() as usize;
    let per = d.colortype()?.num_samples() as usize / layout.planes;
    let sample = |at: usize| match &data {
        U8(v) => Ok((v[at / 8] >> (8 - bits - at % 8) & ((1u16 << bits) - 1) as u8) as u16),
        U16(v) => Ok(v[at / 16]),
        _ => Err(tiff::TiffError::LimitsExceeded),
    };
    let mut out = Vec::new();
    for y in 0..height as usize {
        for x in 0..width as usize {
            for i in 0..kept {
                let row = i / per * layout.len + y * layout.row_stride.unwrap().get();
                out.push(sample(row * 8 + (x * per + i % per) * bits)?);
            }
        }
    }
    // 本物はパレットを扱わないので、灰色として読ませて、色はここで引く。
    if c.a == "palette" {
        let palette = d.get_tag_u16_vec(Tag::ColorMap)?;
        let size = 1 << bits;
        out = out.chunks(kept).flat_map(|p| {
            let mut v = vec![palette[p[0] as usize], palette[size + p[0] as usize], palette[2 * size + p[0] as usize]];
            v.extend(p.get(1).map(|&a| (a as u64 * 65535 / (size as u64 - 1)) as u16));
            v
        }).collect();
        (color, bits) = ("Rgb", 16);
    }
    let samples: String = out.iter().map(|v| format!(" {v}")).collect();
    let tag = d.find_tag(Tag::Unknown(c.n as u16))?.map_or(String::new(), |v| tiff_value(&v));
    Ok(format!("{width}x{height} Color.{color} Alpha.{alpha} {bits}{samples}{tag};"))
}

fn tiff(c: &Case) -> Result<String, tiff::TiffError> {
    let mut d = tiff::decoder::Decoder::new(Cursor::new(if c.a == "palette" { &c.q } else { &c.p }))?;
    let mut out = tiff_page(&mut d, c)?;
    while d.more_images() {
        d.next_image()?;
        out += &tiff_page(&mut d, c)?;
    }
    Ok(out)
}

fn cfb_ticks(t: std::time::SystemTime) -> u64 {
    // 1601 年からの 100 ns の数。
    let epoch = 116_444_736_000_000_000u64;
    match t.duration_since(std::time::UNIX_EPOCH) {
        Ok(d) => epoch + (d.as_nanos() / 100) as u64,
        Err(e) => epoch - (e.duration().as_nanos() / 100) as u64,
    }
}

fn cfb(data: Vec<u8>) -> std::io::Result<String> {
    use std::io::Read;
    let mut f = cfb::CompoundFile::open(Cursor::new(data))?;
    let entries: Vec<cfb::Entry> = f.walk().collect();
    let mut out = String::new();
    for e in entries {
        out += &format!("{} {} {} {} {}", e.path().display(), e.state_bits(), cfb_ticks(e.created()), cfb_ticks(e.modified()), bytes(&e.clsid().to_bytes_le()));
        if e.is_stream() {
            let mut data = vec![];
            // 途中で切れたストリームを、本物は短いまま返すことがある。
            let whole = f.open_stream(e.path())?.read_to_end(&mut data).is_ok_and(|n| n as u64 == e.len());
            out += &format!("{} {}", e.len(), if whole { bytes(&data) } else { "error ".into() });
        }
    }
    Ok(out)
}

fn cfb_write(c: &Case) -> std::io::Result<String> {
    use std::io::Write;
    use std::time::{Duration, SystemTime};
    let version = if c.n == 1 { cfb::Version::V4 } else { cfb::Version::V3 };
    let mut f = cfb::CompoundFile::create_with_version(version, Cursor::new(vec![]))?;
    let start = SystemTime::UNIX_EPOCH - Duration::from_secs(11_644_473_600);
    for (i, path) in c.ss.iter().enumerate() {
        let (kind, x) = (c.xs[2 * i], c.xs[2 * i + 1]);
        let before: Vec<_> = f.walk().map(|e| e.path().to_owned()).collect();
        if kind == 0 && f.exists(path) {
            return Err(std::io::ErrorKind::AlreadyExists.into());
        }
        if kind < 2 {
            f.create_storage_all(if kind == 0 { path } else { path.rsplit_once('/').map_or("", |p| p.0) })?;
        }
        if kind == 1 {
            let data: Vec<u8> = (0..x).map(|k| (i as u64 + k * k) as u8).collect();
            f.create_new_stream(path)?.write_all(&data)?;
        }
        // 途中の置き場には今の時刻が付くので、消しておく。
        let made: Vec<_> = f.walk().map(|e| e.path().to_owned()).filter(|p| !before.contains(p)).collect();
        for p in made {
            f.set_created_time(&p, start)?;
            f.set_modified_time(&p, start)?;
        }
        if kind != 1 {
            let mut class = [7; 16];
            class[0] = i as u8;
            if !f.is_stream(path) {
                f.set_storage_clsid(path, uuid::Uuid::from_bytes_le(class))?;
            }
            f.set_state_bits(path, 9)?;
            f.set_created_time(path, start + Duration::from_nanos(x * 100))?;
            f.set_modified_time(path, start + Duration::from_nanos(i as u64 * 100))?;
        }
    }
    cfb(f.into_inner().into_inner())
}

#[derive(Default)]
struct TtfPath(String);

impl TtfPath {
    // 最も短い書き方が 2 つある値があるので、10 進数では比べられない。0.0 を足すのは、-0.0 をなくすため。
    fn add(&mut self, name: char, points: &[f32]) {
        self.0.push(name);
        for &x in points {
            self.0 += &format!("{:x} ", (x + 0.0).to_bits());
        }
    }
}

impl ttf_parser::OutlineBuilder for TtfPath {
    fn move_to(&mut self, x: f32, y: f32) {
        self.add('M', &[x, y]);
    }
    fn line_to(&mut self, x: f32, y: f32) {
        self.add('L', &[x, y]);
    }
    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) {
        self.add('Q', &[x1, y1, x, y]);
    }
    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) {
        self.add('C', &[x1, y1, x2, y2, x, y]);
    }
    fn close(&mut self) {
        self.add('Z', &[]);
    }
}

fn ttf(c: &Case) -> Result<String, ttf_parser::FaceParsingError> {
    let f = ttf_parser::Face::parse(&c.p, c.n as u32)?;
    let mut out = format!("{} {} {} {} {} ", f.units_per_em(), f.number_of_glyphs(), f.ascender(), f.descender(), f.line_gap());
    out += &format!("{} {} {} {} ", f.weight().to_number(), f.width().to_number(), f.is_italic(), f.is_bold());
    out += &format!("{} {} {} {} ", f.is_monospaced(), (f.italic_angle() * 65536.0) as i64, f.x_height().unwrap_or(0), f.capital_height().unwrap_or(0));
    if let Some(u) = f.underline_metrics() {
        out += &format!("{} {}", u.position, u.thickness);
    }
    for n in f.names() {
        if let Some(s) = n.to_string() {
            let platform = if n.platform_id == ttf_parser::PlatformId::Windows { 3 } else { 0 };
            out += &format!("; {} {platform} {} {}", n.name_id, n.language_id, text(&s));
        }
    }
    let char = |x: u64| char::from_u32(x as u32).unwrap();
    for &x in &c.xs {
        out += &format!(" {x}={}", f.glyph_index(char(x)).map_or(0, |g| g.0));
    }
    for x in c.ys.chunks(2) {
        out += &format!(" {}", f.glyph_variation_index(char(x[0]), char(x[1])).map_or(0, |g| g.0));
    }
    for g in 0..=f.number_of_glyphs() {
        let id = ttf_parser::GlyphId(g);
        let right = ttf_parser::GlyphId((g as u64 * 7 % f.number_of_glyphs() as u64) as u16);
        // 本物は表ごとに引く形なので、横書きのものを足し合わせる。
        let kerns = f.tables().kern.into_iter().flat_map(|t| t.subtables).filter(|t| t.horizontal && !t.has_cross_stream && !t.variable);
        let kerning: i64 = kerns.filter_map(|t| t.glyphs_kerning(id, right)).map(i64::from).sum();
        out += &format!("; {} {} {kerning} ", f.glyph_hor_advance(id).unwrap_or(0), f.glyph_hor_side_bearing(id).unwrap_or(0));
        let mut path = TtfPath::default();
        if let Some(b) = f.outline_glyph(id, &mut path) {
            out += &format!("{}{} {} {} {}", path.0, b.x_min, b.y_min, b.x_max, b.y_max);
        }
    }
    Ok(out)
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
        "ixdtf" => or_error(ixdtf_moment(c)),
        "iso8601" => iso8601_moment(c).unwrap_or("error".into()),
        "iso8601.time" => or_error(ixdtf_time(c)),
        "iso8601.duration" => or_error(ixdtf_duration(c)),
        "sourcemap" => or_error(sourcemap(c)),
        "sourcemap.url" => or_error(sourcemap_url(c)),
        "tiff" => quiet(|| or_error(tiff(c))).unwrap_or("error".into()),
        "zopfli" => {
            let some = |n: u64| std::num::NonZeroU64::new(n).unwrap();
            let options = zopfli::Options { iteration_count: some(c.n as u64), iterations_without_improvement: some(c.xs[0]), maximum_block_splits: c.xs[1] as u16 };
            let format = match &c.a[..] {
                "gzip" => zopfli::Format::Gzip,
                "zlib" => zopfli::Format::Zlib,
                _ => zopfli::Format::Deflate,
            };
            let mut out = Vec::new();
            zopfli::compress(options, format, &c.p[..], &mut out).unwrap();
            bytes(&out)
        }
        "fax.g3" | "fax.g4" => fax(c).map_or("error".into(), |v| bytes(&v)),
        "fax.encode" => {
            let mut encoder = fax::encoder::Encoder::new(fax::VecWriter::new());
            for row in c.p.chunks(c.n.div_ceil(8)) {
                let color = |black| if black { fax::Color::Black } else { fax::Color::White };
                encoder.encode_line(fax::slice_bits(row).map(color).take(c.n), c.n as u16).unwrap();
            }
            bytes(&encoder.finish().unwrap().finish())
        }
        "cfb" => or_error(cfb(c.p.clone())),
        "cfb.write" => or_error(cfb_write(c)),
        "ttf" => or_error(ttf(c)),
        _ => return None,
    })
}
