//! データ形式と HTTP・メールの見出し
use crate::crypto::bytes;
use crate::{row, text, Case};
use iri_string::types::{IriReferenceStr, IriStr, UriStr};
use parity_scale_codec::{Compact, DecodeAll, Encode};
use serde::de::{Deserialize, Deserializer, MapAccess, SeqAccess, Visitor};
use serde::ser::{Serialize, SerializeMap, Serializer};
use sfv::{FieldType, Parser};
use std::fmt;
use std::io::Read;

/// 重複した見出しも順序もそのまま残す木。数の書き方は oracle_formats.blood の formats_number と同じ。
enum Tree {
    Null,
    Bool(bool),
    Int(i128),
    Float(f64),
    Str(String),
    List(Vec<Tree>),
    Map(Vec<(String, Tree)>),
}

impl fmt::Display for Tree {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Tree::Null => write!(f, "null"),
            Tree::Bool(b) => write!(f, "{b}"),
            Tree::Int(n) => write!(f, "{n}"),
            Tree::Float(x) if x.is_nan() => write!(f, "NaN"),
            Tree::Float(x) => write!(f, "#{:016x}", x.to_bits()),
            Tree::Str(s) => write!(f, "{}", text(s)),
            Tree::List(v) => {
                write!(f, "[")?;
                v.iter().try_for_each(|x| write!(f, "{x},"))?;
                write!(f, "]")
            }
            Tree::Map(m) => {
                write!(f, "{{")?;
                m.iter().try_for_each(|(k, x)| write!(f, "{}:{x},", text(k)))?;
                write!(f, "}}")
            }
        }
    }
}

struct TreeVisitor;

impl<'de> Visitor<'de> for TreeVisitor {
    type Value = Tree;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "a value")
    }
    fn visit_unit<E>(self) -> Result<Tree, E> {
        Ok(Tree::Null)
    }
    fn visit_none<E>(self) -> Result<Tree, E> {
        Ok(Tree::Null)
    }
    fn visit_some<D: Deserializer<'de>>(self, d: D) -> Result<Tree, D::Error> {
        Tree::deserialize(d)
    }
    fn visit_bool<E>(self, b: bool) -> Result<Tree, E> {
        Ok(Tree::Bool(b))
    }
    fn visit_u64<E>(self, n: u64) -> Result<Tree, E> {
        Ok(Tree::Int(n.into()))
    }
    fn visit_i64<E>(self, n: i64) -> Result<Tree, E> {
        Ok(Tree::Int(n.into()))
    }
    fn visit_f64<E>(self, x: f64) -> Result<Tree, E> {
        Ok(Tree::Float(x))
    }
    fn visit_str<E>(self, s: &str) -> Result<Tree, E> {
        Ok(Tree::Str(s.into()))
    }
    fn visit_seq<A: SeqAccess<'de>>(self, mut a: A) -> Result<Tree, A::Error> {
        let mut v = vec![];
        while let Some(x) = a.next_element()? {
            v.push(x);
        }
        Ok(Tree::List(v))
    }
    fn visit_map<A: MapAccess<'de>>(self, mut a: A) -> Result<Tree, A::Error> {
        let mut m = vec![];
        while let Some(e) = a.next_entry()? {
            m.push(e);
        }
        Ok(Tree::Map(m))
    }
}

impl<'de> Deserialize<'de> for Tree {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Tree, D::Error> {
        d.deserialize_any(TreeVisitor)
    }
}

impl Serialize for Tree {
    fn serialize<S: Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        match self {
            Tree::Null => s.serialize_none(),
            Tree::Bool(b) => s.serialize_bool(*b),
            Tree::Int(n) => match u64::try_from(*n) {
                Ok(n) => s.serialize_u64(n),
                Err(_) => s.serialize_i64(*n as i64),
            },
            Tree::Float(x) => s.serialize_f64(*x),
            Tree::Str(t) => s.serialize_str(t),
            Tree::List(v) => s.collect_seq(v),
            Tree::Map(m) => {
                let mut out = s.serialize_map(Some(m.len()))?;
                m.iter().try_for_each(|(k, x)| out.serialize_entry(k, x))?;
                out.end()
            }
        }
    }
}

fn or_error<T: fmt::Display, E>(r: Result<T, E>) -> String {
    r.map_or("error".into(), |x| x.to_string())
}

fn text_or<E>(r: Result<String, E>) -> String {
    r.map_or("error".into(), |s| text(&s))
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "json5" => or_error(json5::from_str::<Tree>(&c.a)),
        "json5.print" => text_or(json5::from_str::<Tree>(&c.a).and_then(|t| json5::to_string(&t))),
        "json_comments" => {
            // 分割して読ませると、切れ目をまたぐコンマが消えない。一度に全部読ませ、閉じ忘れは次の空の読み込みで知る。
            let mut whole = json_strip_comments::StripComments::new(c.a.as_bytes());
            let mut out = c.a.clone().into_bytes();
            let done = whole.read(&mut out).and_then(|_| whole.read(&mut [0])).is_ok();
            // ブロックの中の改行まで空白にされると行番号がずれるので、こちらでは残す。
            out.iter_mut().zip(c.a.bytes()).filter(|(_, b)| *b == b'\n').for_each(|(o, b)| *o = b);
            text_or(if done { String::from_utf8(out) } else { return Some("error".into()) })
        }
        "json_canonical" => text_or(serde_json::from_str::<Tree>(&c.a).and_then(|t| serde_json_canonicalizer::to_string(&t))),
        "jsonpath" => {
            let data: serde_json::Value = serde_json::from_str(&c.b).unwrap();
            text_or(jsonpath_rust::query::js_path(&c.a, &data).map(|all| all.into_iter().map(|n| format!("{}={}\n", n.path, n.val)).collect::<String>()))
        }
        "json_schema" => {
            let read = |s: &str| serde_json::from_str::<serde_json::Value>(s).unwrap();
            let schema = read(&c.a);
            match jsonschema::draft202012::new(&schema) {
                Ok(v) => c.ss.iter().map(|s| broken_rules(&v, &read(s))).collect(),
                Err(_) => "error".into(),
            }
        }
        "data_url" => match data_url::DataUrl::process(&c.a).ok().and_then(|u| u.decode_to_vec().ok().map(|(d, f)| (u, d, f))) {
            Some((u, data, fragment)) => {
                let fragment = fragment.map_or("-".into(), |f| text(&f.to_percent_encoded()));
                text(&unique(u.mime_type()).to_string()) + &bytes(&data) + &fragment
            }
            None => "error".into(),
        },
        "data_url.mime" => match c.a.parse::<data_url::mime::Mime>() {
            Ok(m) => text(&format!("{} {}", unique(&m), m.get_parameter("charset").unwrap_or("-"))),
            Err(_) => "error".into(),
        },
        "http_range" => match http_range_header::parse_range_header(&c.a).map(|r| r.validate(c.n as u64)) {
            Ok(Ok(parts)) => parts.iter().map(|p| row([*p.start(), p.end() + 1])).collect(),
            Ok(Err(http_range_header::RangeUnsatisfiableError::OverlappingRanges)) => "overlap".into(),
            Ok(Err(_)) => "outside".into(),
            Err(_) => "error".into(),
        },
        "http_auth" => match http_auth::parse_challenges(&c.a) {
            Ok(all) if !all.is_empty() => all.iter().map(|x| {
                let params = x.params.iter().map(|(k, v)| format!("{}={}", text(&k.to_ascii_lowercase()), text(&v.to_unescaped())));
                text(x.scheme) + &params.collect::<String>()
            }).collect(),
            _ => "error".into(),
        },
        "http_auth.answer" => answers(c),
        "ini" => match ini::Ini::load_from_str(&c.a) {
            Ok(ini) => {
                let shown = ini.iter().filter(|(name, all)| name.is_some() || !all.is_empty());
                let mut out: String = shown.map(|(name, all)| {
                    all.iter().fold(format!("[{}]", text(name.unwrap_or(""))), |out, (k, v)| out + &text(k) + "=" + &text(v))
                }).collect();
                for name in &c.ss {
                    // [] という節は、こちらでは最初の節より前と同じ空の名前になる。
                    let before = ini.section_all(None::<&str>).filter(|_| name.is_empty());
                    out += &text(before.chain(ini.section_all(Some(name))).find_map(|all| all.get("a")).unwrap_or("-"));
                }
                out
            }
            Err(_) => "error".into(),
        },
        "ini.print" => match ini::Ini::load_from_str(&c.a) {
            Ok(ini) => {
                let mut out = vec![];
                ini.write_to(&mut out).unwrap();
                text(std::str::from_utf8(&out).unwrap())
            }
            Err(_) => "error".into(),
        },
        "nested_query" => or_error(serde_qs::from_str::<Top>(&c.a).map(|t| t.0)),
        "nested_query.print" => text_or(serde_json::from_str::<Tree>(&c.a).map_err(|_| ()).and_then(|t| serde_qs::to_string(&t).map_err(|_| ()))),
        "structured_fields.item" => match Parser::new(&c.a).parse::<sfv::Item>() {
            Ok(x) => item(&x) + &text(&x.serialize()),
            Err(_) => "error".into(),
        },
        "structured_fields.list" => match Parser::new(&c.a).parse::<sfv::List>() {
            Ok(all) => all.iter().map(member).collect::<String>() + &text(&all.serialize().unwrap_or_default()),
            Err(_) => "error".into(),
        },
        "structured_fields.dictionary" => match Parser::new(&c.a).parse::<sfv::Dictionary>() {
            Ok(all) => {
                let members: String = all.iter().map(|(k, m)| text(k.as_str()) + "=" + &member(m)).collect();
                members + &text(&all.serialize().unwrap_or_default())
            }
            Err(_) => "error".into(),
        },
        "rlp" => rlp_tree(&c.p).unwrap_or("error".into()),
        "rlp.write" => {
            let mut out = rlp::RlpStream::new();
            to_rlp(&serde_json::from_str(&c.a).unwrap(), &mut out);
            bytes(&out.out())
        }
        "borsh" => match borsh::from_slice::<Plain<(f32, f64), Option<u32>, Vec<u16>>>(&c.p) {
            Ok(((a, b, n, m, t), (x, y), o, s, d, v)) => {
                row([a.into(), b.into(), n.into(), m, t.into()]) + &row([x.to_bits().into(), y.to_bits()])
                    + &o.map_or(String::new(), |n| n.to_string()) + &text(&s) + &bytes(&d) + &v.iter().map(|n| format!("{n},")).collect::<String>()
            }
            Err(_) => "error".into(),
        },
        "borsh.write" => crate::put_bytes(borsh::to_vec(&(c.n == 1, c.fs[0] as f32, c.fs[1], &c.a, &c.p, &c.xs)).ok()),
        "scale" => match <Plain<Option<bool>, Compact<u64>, Vec<Compact<u64>>>>::decode_all(&mut &c.p[..]) {
            Ok(((a, b, n, m, t), o, x, s, d, v)) => {
                row([a.into(), b.into(), n.into(), m, t.into()]) + &o.map_or(String::new(), |b| b.to_string()) + &row([x.0])
                    + &text(&s) + &bytes(&d) + &v.iter().map(|n| format!("{},", n.0)).collect::<String>()
            }
            Err(_) => "error".into(),
        },
        "scale.write" => {
            let xs: Vec<_> = c.xs.iter().map(|n| Compact(*n)).collect();
            bytes(&(c.n == 1, &c.a, &c.p, xs).encode())
        }
        "bson" => match bson::RawDocument::from_bytes(&c.p).map_err(|_| ()).and_then(|d| Ok((d, document(d)?))) {
            Ok((d, shown)) => {
                let found = d.get(&c.a).unwrap().map_or(String::new(), |v| bson_value(v).unwrap());
                shown + &found + &bytes(&bson::Document::try_from(d).unwrap().to_vec().unwrap())
            }
            Err(_) => "error".into(),
        },
        "multipart" => or_error(now(async {
            let part = || multer::Multipart::new(futures_util::stream::iter([Ok::<_, std::io::Error>(c.p.clone())]), &c.a);
            // 1 つの欄は 1 度しか読めないので、文字とバイト列のために 2 つ並べて読む。
            let (mut texts, mut whole, mut out) = (part(), part(), String::new());
            while let Some(f) = texts.next_field().await? {
                let kind = f.headers().get("content-type").map_or("-".into(), |v| String::from_utf8_lossy(v.as_bytes()));
                out += &(text(f.name().unwrap_or("-")) + &text(f.file_name().unwrap_or("-")) + &text(&kind) + &text(&f.text().await?));
                out += &bytes(&whole.next_field().await?.unwrap().bytes().await?);
            }
            Ok::<_, multer::Error>(out)
        })),
        "multipart.boundary" => text(&multer::parse_boundary(&c.a).unwrap_or("error".into())),
        "mail" => or_error(mailparse::parse_mail(&c.p).map(|p| mail(&p))),
        "mail.date" => or_error(mailparse::dateparse(&c.a)),
        "mail.addresses" => {
            let header = format!("To: {}", c.a);
            match mailparse::addrparse_header(&mailparse::parse_header(header.as_bytes()).unwrap().0) {
                Ok(all) => all.iter().map(|x| match x {
                    mailparse::MailAddr::Single(m) => mailbox(m),
                    mailparse::MailAddr::Group(g) => format!("{}{{{}}}", text(&g.group_name), g.addrs.iter().map(mailbox).collect::<String>()),
                }).collect(),
                Err(_) => "error".into(),
            }
        }
        "iri" => or_error(IriReferenceStr::new(&c.a).map(|i| {
            let whole = i.authority_components();
            let parts = [i.scheme_str(), i.authority_str(), Some(i.path_str()), i.query_str(), i.fragment_str(), whole.and_then(|a| a.userinfo()), whole.map(|a| a.host()), whole.and_then(|a| a.port())];
            parts.map(|x| text(x.unwrap_or("-"))).concat() + &format!("{} {}", i.encode_to_uri(), c.a.is_ascii())
        })),
        "iri.resolve" => or_error(IriStr::new(&c.a).and_then(|base| Ok(IriReferenceStr::new(&c.b)?.resolve_against(base.to_absolute()).to_string()))),
        "iri.normalize" if c.n == 1 => or_error(IriStr::new(&c.a).map(|i| i.normalize())),
        "iri.normalize" => or_error(UriStr::new(&c.a).map(|i| i.normalize())),
        "ron" => or_error(ron::from_str::<Ron>(&c.a).map(|v| v.0 + " true true")),
        "ron.print" => or_error(ron::from_str::<ron::Value>(&c.a).map(|v| {
            let a = match &v {
                ron::Value::Map(m) => m.get(&ron::Value::String("a".into())).map(|x| ron::to_string(x).unwrap()),
                _ => None,
            };
            text(&format!("{} {} {}", ron::to_string(&v).unwrap(), ron::ser::to_string_pretty(&v, Default::default()).unwrap(), a.unwrap_or("-".into())))
        })),
        "plist" => or_error(if c.p.starts_with(b"bplist00") { plist::Value::from_reader(std::io::Cursor::new(&c.p)) } else { plist::Value::from_reader_xml(&c.p[..]) }.map(|v| {
            let (mut xml, mut binary) = (vec![], vec![]);
            // Blood 側は Apple と同じ書き方をする。
            let apples = [("&quot;", "\""), ("&apos;", "'"), ("<real>inf<", "<real>+infinity<"), ("<real>-inf<", "<real>-infinity<"), ("<real>NaN<", "<real>nan<")];
            let written = v.to_writer_xml(&mut xml).map(|_| apples.iter().fold(String::from_utf8(xml).unwrap(), |s, (from, to)| s.replace(from, to)));
            v.to_writer_binary(&mut binary).unwrap();
            apple(&v) + &text_or(written) + &bytes(&binary)
        })),
        _ => return None,
    })
}

fn apple(v: &plist::Value) -> String {
    use plist::Value::*;
    let epoch = std::time::UNIX_EPOCH + std::time::Duration::from_secs(978_307_200);
    match v {
        Boolean(b) => b.to_string(),
        Integer(n) => n.to_string(),
        Real(x) => format!("#{}", x.to_bits()),
        String(s) => text(s),
        Data(d) => bytes(d),
        Date(d) => {
            let at: std::time::SystemTime = (*d).into();
            format!("@{}", at.duration_since(epoch).map_or_else(|e| -(e.duration().as_millis() as i64), |d| d.as_millis() as i64))
        }
        Uid(id) => format!("uid{}", id.get()),
        Array(all) => format!("[{}]", all.iter().map(|x| apple(x) + ",").collect::<std::string::String>()),
        Dictionary(all) => format!("{{{}}}", all.iter().map(|(k, x)| text(k) + ":" + &apple(x) + ",").collect::<std::string::String>()),
        _ => unreachable!(),
    }
}

/// RON の値を、読んだ順のまま文字列にしたもの。名前はここには届かない。
struct Ron(String);

struct RonVisitor;

impl<'de> Visitor<'de> for RonVisitor {
    type Value = Ron;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "a value")
    }
    fn visit_unit<E>(self) -> Result<Ron, E> {
        Ok(Ron("()".into()))
    }
    fn visit_none<E>(self) -> Result<Ron, E> {
        Ok(Ron("~".into()))
    }
    fn visit_some<D: Deserializer<'de>>(self, d: D) -> Result<Ron, D::Error> {
        Ok(Ron("?".to_owned() + &Ron::deserialize(d)?.0))
    }
    fn visit_bool<E>(self, b: bool) -> Result<Ron, E> {
        Ok(Ron(b.to_string()))
    }
    fn visit_u64<E>(self, n: u64) -> Result<Ron, E> {
        Ok(Ron(n.to_string()))
    }
    fn visit_i64<E>(self, n: i64) -> Result<Ron, E> {
        Ok(Ron(n.to_string()))
    }
    fn visit_f64<E>(self, x: f64) -> Result<Ron, E> {
        Ok(Ron(Tree::Float(x).to_string()))
    }
    fn visit_char<E>(self, c: char) -> Result<Ron, E> {
        Ok(Ron("'".to_owned() + &text(&c)))
    }
    fn visit_str<E>(self, s: &str) -> Result<Ron, E> {
        Ok(Ron(text(s)))
    }
    fn visit_bytes<E>(self, b: &[u8]) -> Result<Ron, E> {
        Ok(Ron("b".to_owned() + &bytes(b)))
    }
    fn visit_seq<A: SeqAccess<'de>>(self, mut a: A) -> Result<Ron, A::Error> {
        let mut out = String::from("[");
        while let Some(Ron(x)) = a.next_element()? {
            out += &(x + ",");
        }
        Ok(Ron(out + "]"))
    }
    fn visit_map<A: MapAccess<'de>>(self, mut a: A) -> Result<Ron, A::Error> {
        let mut out = String::from("{");
        while let Some((Ron(k), Ron(x))) = a.next_entry()? {
            out += &(k + ":" + &x + ",");
        }
        Ok(Ron(out + "}"))
    }
}

impl<'de> Deserialize<'de> for Ron {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Ron, D::Error> {
        d.deserialize_any(RonVisitor)
    }
}

/// 待つものが無い非同期の処理を、その場で終わりまで進める。
fn now<T>(work: impl std::future::Future<Output = T>) -> T {
    let mut work = std::pin::pin!(work);
    loop {
        if let std::task::Poll::Ready(x) = work.as_mut().poll(&mut std::task::Context::from_waker(std::task::Waker::noop())) {
            return x;
        }
    }
}

fn mailbox(m: &mailparse::SingleInfo) -> String {
    format!("{}<{}>", text(m.display_name.as_deref().unwrap_or("-")), text(&m.addr))
}

fn mail(p: &mailparse::ParsedMail) -> String {
    use mailparse::{body::Body, DispositionType};
    let content = |value: &str, params: &std::collections::BTreeMap<String, String>| {
        text(value) + &params.iter().map(|(k, v)| format!(";{}={}", text(k), text(v))).collect::<String>()
    };
    let headers: String = p.headers.iter().map(|h| format!("{}:{},", text(&h.get_key()), text(&h.get_value()))).collect();
    let d = p.get_content_disposition();
    let disposition = match &d.disposition {
        DispositionType::Inline => "inline",
        DispositionType::Attachment => "attachment",
        DispositionType::FormData => "form-data",
        DispositionType::Extension(s) => s,
    };
    let raw = match p.get_body_encoded() {
        Body::Base64(b) | Body::QuotedPrintable(b) => b.get_raw(),
        Body::SevenBit(b) | Body::EightBit(b) => b.get_raw(),
        Body::Binary(b) => b.get_raw(),
    };
    format!("{{{headers}{}|{}{}{}{}{}}}", content(&p.ctype.mimetype, &p.ctype.params), content(disposition, &d.params), bytes(raw),
        p.get_body_raw().map_or("error".into(), |b| bytes(&b)), text_or(p.get_body()), p.subparts.iter().map(mail).collect::<String>())
}

struct Top(Tree);

impl<'de> Deserialize<'de> for Top {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Top, D::Error> {
        match d.deserialize_map(TreeVisitor)? {
            t @ Tree::Map(_) => Ok(Top(t)),
            _ => Err(serde::de::Error::custom("not a map")),
        }
    }
}

fn bare(v: &sfv::BareItem) -> String {
    match v {
        sfv::BareItem::Integer(n) => n.to_string(),
        sfv::BareItem::Decimal(n) => format!("{}/1000", n.as_integer_scaled_1000()),
        sfv::BareItem::String(s) => text(s.as_str()),
        sfv::BareItem::Token(s) => s.to_string(),
        sfv::BareItem::ByteSequence(b) => bytes(b),
        sfv::BareItem::Boolean(b) => b.to_string(),
        sfv::BareItem::Date(d) => format!("@{}", d.unix_seconds()),
        sfv::BareItem::DisplayString(s) => format!("%{}", text(s)),
    }
}

fn params(all: &sfv::Parameters) -> String {
    all.iter().map(|(k, v)| format!(";{k}={}", bare(v))).collect()
}

fn item(x: &sfv::Item) -> String {
    bare(&x.bare_item) + &params(&x.params) + " "
}

fn member(m: &sfv::ListEntry) -> String {
    match m {
        sfv::ListEntry::Item(x) => item(x),
        sfv::ListEntry::InnerList(l) => format!("({}){} ", l.items.iter().map(item).collect::<String>(), params(&l.params)),
    }
}

/// 長さと中身がぴったり合うことを、子も含めて確かめる。
fn rlp_tree(data: &[u8]) -> Option<String> {
    let r = rlp::Rlp::new(data);
    let info = r.payload_info().ok()?;
    if info.total() != data.len() {
        return None;
    }
    if r.is_data() {
        let content = r.decoder().decode_value(|b| Ok(b.to_vec())).ok()?;
        return Some(bytes(&content) + &r.as_val::<u64>().map_or("-".into(), |n| n.to_string()));
    }
    let (mut rest, mut out) = (&data[info.header_len..], "[".to_string());
    while !rest.is_empty() {
        let (child, more) = rest.split_at(rlp::Rlp::new(rest).payload_info().ok()?.total());
        out += &rlp_tree(child)?;
        rest = more;
    }
    Some(out + "]")
}

fn to_rlp(v: &serde_json::Value, out: &mut rlp::RlpStream) {
    match v {
        serde_json::Value::String(s) => out.append(s),
        serde_json::Value::Array(v) => {
            out.begin_list(v.len());
            v.iter().for_each(|x| to_rlp(x, out));
            return;
        }
        n => out.append(&n.as_u64().unwrap()),
    };
}

/// borsh と SCALE で同じ並びの型を読む。
type Plain<A, B, C> = ((u8, u16, u32, u64, bool), A, B, String, Vec<u8>, C);

fn document(d: &bson::RawDocument) -> Result<String, ()> {
    let mut out = "{".to_string();
    for e in d.iter() {
        let (k, v) = e.map_err(|_| ())?;
        out += &format!("{}:{},", text(k.as_str()), bson_value(v)?);
    }
    Ok(out + "}")
}

fn bson_value(v: bson::RawBsonRef) -> Result<String, ()> {
    use bson::RawBsonRef::*;
    Ok(match v {
        Double(x) => format!("#{}", x.to_bits()),
        String(s) => text(s),
        Document(d) => document(d)?,
        Array(a) => {
            let all: Result<Vec<_>, ()> = a.into_iter().map(|x| bson_value(x.map_err(|_| ())?)).collect();
            format!("[{}]", all?.iter().map(|x| format!("{x},")).collect::<std::string::String>())
        }
        Binary(b) => format!("bin{}{}", u8::from(b.subtype), bytes(b.bytes)),
        Undefined => "undefined".into(),
        ObjectId(id) => "id".to_string() + &bytes(&id.bytes()),
        Boolean(b) => b.to_string(),
        DateTime(t) => format!("@{}", t.timestamp_millis()),
        Null => "null".into(),
        RegularExpression(r) => format!("/{}{}", text(r.pattern.as_str()), text(r.options.as_str())),
        DbPointer(_) => "ref".into(),
        JavaScriptCode(s) => "code".to_string() + &text(s),
        Symbol(s) => "symbol".to_string() + &text(s),
        JavaScriptCodeWithScope(c) => "scope".to_string() + &text(c.code) + &document(c.scope)?,
        Int32(n) => format!("{n}i"),
        Timestamp(t) => format!("{}/{}", t.time, t.increment),
        Int64(n) => format!("{n}l"),
        Decimal128(d) => "dec".to_string() + &bytes(&d.bytes()),
        MinKey => "min".into(),
        MaxKey => "max".into(),
    })
}

/// 名前の重複を、本物は小文字に直す前の綴りで調べるので、大文字を含む名前は 2 つ残ってしまう。
fn unique(m: &data_url::mime::Mime) -> data_url::mime::Mime {
    let mut m = m.clone();
    let all = std::mem::take(&mut m.parameters);
    for (k, v) in all {
        if !m.parameters.iter().any(|p| p.0 == k) {
            m.parameters.push((k, v));
        }
    }
    m
}

fn answers(c: &Case) -> String {
    use http_auth::{PasswordClient, PasswordParams};
    // RFC 7616 は本文のハッシュを使うが、本物は本文をそのまま使う。先に求めたハッシュ(q は MD5、r は SHA-256)を本文として渡す。
    let p = |sha: bool| PasswordParams { method: &c.ss[0], uri: &c.ss[1], username: &c.ss[2], password: &c.ss[3], body: (c.n == 1).then_some(if sha { &c.r[..] } else { &c.q[..] }) };
    // 本物は最初に使える Digest を見つけるとそこで読むのをやめ、後ろの誤りを見逃す。
    let Ok(all) = http_auth::parse_challenges(&c.a) else { return "error".into() };
    let answer = |client: &mut PasswordClient| match client {
        PasswordClient::Digest(d) => text_or(d.respond_with_testing_cnonce(&p(d.algorithm() == http_auth::digest::Algorithm::Sha256), &c.b)),
        basic => text_or(basic.respond(&p(false))),
    };
    let mut out = PasswordClient::try_from(&c.a[..]).map_or("error".into(), |mut client| answer(&mut client));
    for x in &all {
        if let Ok(mut d @ PasswordClient::Digest(_)) = PasswordClient::try_from(x) {
            out += &(answer(&mut d) + &answer(&mut d));
        }
    }
    out
}

// 許されない名前は、本物は入れ物ごとに 1 つの誤りにまとめるが、Blood 側はその値ごとに分ける。
fn broken_rules(v: &jsonschema::Validator, value: &serde_json::Value) -> String {
    use jsonschema::error::ValidationErrorKind as Kind;
    let mut lines: Vec<String> = vec![];
    for e in v.iter_errors(value) {
        let (at, rule) = (e.instance_path().to_string(), e.schema_path().to_string());
        let under = |name: &str| format!("{at}/{} {rule} ", name.replace('~', "~0").replace('/', "~1"));
        match e.kind() {
            Kind::AdditionalProperties { unexpected } | Kind::UnevaluatedProperties { unexpected } => {
                lines.extend(unexpected.iter().map(|x| under(x)))
            }
            Kind::PropertyNames { error } => lines.push(under(error.instance().as_str().unwrap())),
            Kind::FalseSchema if rule.ends_with("/propertyNames") => lines.extend(e.instance().as_object().unwrap().keys().map(|x| under(x))),
            Kind::Required { property } => lines.push(format!("{at} {rule} {}", property.as_str().unwrap())),
            _ => lines.push(format!("{at} {rule} ")),
        }
    }
    lines.sort();
    text(&format!("{}\n{}", v.is_valid(value), lines.join("\n")))
}
