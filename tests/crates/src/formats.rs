//! データ形式と HTTP・メールの見出し
use crate::crypto::bytes;
use crate::{row, text, Case};
use serde::de::{Deserialize, Deserializer, MapAccess, SeqAccess, Visitor};
use serde::ser::{Serialize, SerializeMap, Serializer};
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
            Tree::Null => s.serialize_unit(),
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
        _ => return None,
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
