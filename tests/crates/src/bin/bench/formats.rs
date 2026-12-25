//! bench/formats.blood と対になる。値の木を返す場面は、書き直したものを時計の外で比べる。
use crate::*;
use parity_scale_codec::{Compact, DecodeAll, Encode};
use serde_json::Value;
use std::io::Read;

enum Rlp {
    Bytes(Vec<u8>),
    List(Vec<Rlp>),
}
impl rlp::Decodable for Rlp {
    fn decode(r: &rlp::Rlp) -> Result<Self, rlp::DecoderError> {
        if r.is_list() { r.iter().map(|x| x.as_val()).collect::<Result<_, _>>().map(Self::List) } else { r.as_val().map(Self::Bytes) }
    }
}
impl rlp::Encodable for Rlp {
    fn rlp_append(&self, s: &mut rlp::RlpStream) {
        match self {
            Self::Bytes(b) => { b.rlp_append(s) }
            Self::List(v) => { s.append_list::<Rlp, Rlp>(v); }
        }
    }
}

type Record = (u32, String, f64, Vec<u16>, Option<u64>);
type Compacts = (u32, String, Compact<u64>, Vec<Compact<u64>>, Option<bool>);

fn records() -> Vec<Record> {
    let mut dice = Dice::new(31);
    (0..1000).map(|k| (k, dice.pick(WORDS).to_string(), dice.unit(), (0..dice.below(9)).map(|_| dice.next() as u16).collect(), (dice.below(2) == 0).then_some(k as u64 * 77))).collect()
}
fn compacts() -> Vec<Compacts> {
    let mut dice = Dice::new(32);
    (0..1000).map(|k| (k, dice.pick(WORDS).to_string(), Compact(dice.next() >> dice.below(60)), (0..dice.below(9)).map(|_| Compact(dice.next() >> dice.below(64))).collect(), Some(k % 2 == 0))).collect()
}

/// 待つものが無い非同期の処理を、その場で終わりまで進める。
fn now<T>(work: impl std::future::Future<Output = T>) -> T {
    let mut work = std::pin::pin!(work);
    loop {
        if let std::task::Poll::Ready(x) = work.as_mut().poll(&mut std::task::Context::from_waker(std::task::Waker::noop())) { return x }
    }
}

fn form() -> Vec<u8> {
    let mut all = vec![];
    for k in 0..10 {
        all.extend(format!("--edge\r\nContent-Disposition: form-data; name=\"file{k}\"; filename=\"{k}.bin\"\r\nContent-Type: application/octet-stream\r\n\r\n").bytes());
        all.extend(noise(6000 + 100 * k));
        all.extend(b"\r\n");
    }
    all.extend(b"--edge--\r\n");
    all
}

fn letter() -> Vec<u8> {
    let wrap = |s: String| s.as_bytes().chunks(76).map(|l| String::from_utf8_lossy(l) + "\r\n").collect::<String>();
    let mut all = String::from("From: =?utf-8?B?5bGx55Sw?= <yamada@example.com>\r\nTo: someone@example.com\r\nSubject: =?utf-8?Q?caf=C3=A9?= report\r\nDate: Fri, 21 Nov 1997 09:55:06 -0600\r\nContent-Type: multipart/mixed; boundary=\"edge\"\r\n\r\n");
    all += &format!("--edge\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n{}\r\n", quoted_printable::encode_to_str(mixed(1 << 14)));
    all += &format!("--edge\r\nContent-Type: image/png\r\nContent-Disposition: attachment; filename=a.png\r\nContent-Transfer-Encoding: base64\r\n\r\n{}--edge--\r\n",
        wrap(multibase::Base::Base64Pad.encode(noise(48000))));
    all.into_bytes()
}

fn bodies(p: &mailparse::ParsedMail, out: &mut Vec<u8>) {
    if p.subparts.is_empty() { out.extend(p.get_body_raw().unwrap()) }
    p.subparts.iter().for_each(|x| bodies(x, out));
}

fn to_bson(v: Value) -> bson::Bson {
    match v {
        Value::Null => bson::Bson::Null,
        Value::Bool(b) => b.into(),
        Value::Number(n) => n.as_i64().map(bson::Bson::from).unwrap_or_else(|| n.as_f64().unwrap().into()),
        Value::String(s) => s.into(),
        Value::Array(v) => bson::Bson::Array(v.into_iter().map(to_bson).collect()),
        Value::Object(m) => bson::Bson::Document(m.into_iter().map(|(k, x)| (k, to_bson(x))).collect()),
    }
}
fn document() -> Vec<u8> { bson::doc! {"items": to_bson(orders(300))}.to_vec().unwrap() }

/// plist には null がないので、文字にする。
fn no_null(v: Value) -> plist::Value {
    match v {
        Value::Null => plist::Value::String("-".into()),
        Value::Bool(b) => b.into(),
        Value::Number(n) => n.as_u64().map(plist::Value::from).unwrap_or_else(|| n.as_f64().unwrap().into()),
        Value::String(s) => s.into(),
        Value::Array(v) => plist::Value::Array(v.into_iter().map(no_null).collect()),
        Value::Object(m) => plist::Value::Dictionary(m.into_iter().map(|(k, x)| (k, no_null(x))).collect()),
    }
}
fn plist_xml() -> Vec<u8> { let mut out = vec![]; no_null(orders(300)).to_writer_xml(&mut out).unwrap(); out }
fn plist_binary() -> Vec<u8> { let mut out = vec![]; no_null(orders(300)).to_writer_binary(&mut out).unwrap(); out }

/// 結合する文字を、crate は \u{…} と書き、移植はそのまま書く。どちらの読み方も同じなので、入力から除く。
fn ron_text() -> String {
    let plain: String = orders(300).to_string().chars().filter(|c| matches!(c, '"' | '\\') || c.escape_debug().count() == 1).collect();
    ron::to_string(&serde_json::from_str::<ron::Value>(&plain).unwrap()).unwrap()
}

const SCHEMA: &str = r##"{"type": "array", "items": {"type": "object", "required": ["id", "name"], "additionalProperties": false, "properties": {
    "active": {"type": "boolean"}, "id": {"type": "integer", "minimum": 0}, "name": {"type": "string", "minLength": 1, "pattern": "^[^0-9]+"},
    "note": {"anyOf": [{"type": "null"}, {"type": "string", "maxLength": 400}]}, "price": {"$ref": "#/$defs/price"},
    "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 5}, "to": {"type": "object", "required": ["city"], "properties": {"city": {"enum": ["東京", "Paris", "Oslo", "New York"]}}}}},
    "$defs": {"price": {"type": "number", "exclusiveMaximum": 100000}}}"##;

pub fn all() -> Vec<Bench> {
    let json = |count| Input::text(orders(count).to_string());
    let loose = || {
        let s = serde_json::to_string_pretty(&orders(300)).unwrap();
        s.lines().enumerate().map(|(k, l)| if k % 9 == 0 { format!("{l} // {k}\n") } else if k % 13 == 0 { format!("/* {k} */ {l}\n") } else { format!("{l}\n") }).collect::<String>()
    };
    let queries = || Input::texts((0..200).map(|k| format!("a[b][]={k}&a[b][]=x+y&a[c]=%E6%97%A5&name=value{k}&z[0][m]=2&z[0][n]=1&z[1][n]=3")).collect());
    vec![
        bench("json5.parse", "json5", "90 KiB with comments", Input::text(loose()), |i, t, out| out.text(&t.time(i, |i| json5::from_str::<Value>(&i.s).unwrap()).to_string())),
        bench("json5.print", "json5", "300 records", json(300), |i, t, out| {
            let v: Value = serde_json::from_str(&i.s).unwrap();
            out.text(&t.time(&v, |v| json5::to_string(v).unwrap()))
        }),
        bench("json_comments.strip", "json-strip-comments", "90 KiB with comments", Input::text(loose()), |i, t, out| {
            out.bytes(&t.time(i, |i| { let mut all = vec![0; i.s.len()]; let n = json_strip_comments::StripComments::new(i.s.as_bytes()).read(&mut all).unwrap(); assert_eq!(n, i.s.len()); all }))
        }),
        bench("json_canonical.print", "serde_json_canonicalizer", "300 records", json(300), |i, t, out| {
            let v: Value = serde_json::from_str(&i.s).unwrap();
            out.text(&t.time(&v, |v| serde_json_canonicalizer::to_string(v).unwrap()))
        }),
        bench("jsonpath.query", "jsonpath-rust", "Three queries on 300 records", json(300), |i, t, out| {
            use jsonpath_rust::query::js_path_vals;
            let v: Value = serde_json::from_str(&i.s).unwrap();
            out.texts(t.time(&v, |v| ["$[?@.price < 3000].name", "$..city", "$[10:90:3].tags[0]"].iter().map(|p| js_path_vals(p, v).unwrap().into_iter().cloned().collect::<Vec<_>>()).collect::<Vec<_>>()).iter().flatten().map(|x| x.to_string()))
        }),
        bench("json_schema.accepts", "jsonschema", "300 records", json(300), |i, t, out| {
            let v = jsonschema::draft202012::new(&serde_json::from_str(SCHEMA).unwrap()).unwrap();
            let data: Value = serde_json::from_str(&i.s).unwrap();
            out.num(t.time(&(v, data), |(v, data)| v.is_valid(data)) as u64)
        }),
        bench("data_url.parse", "data-url", "64 KiB in base64", Input::text(format!("data:image/png;name=a.png;base64,{}", multibase::Base::Base64Pad.encode(noise(1 << 16)))), |i, t, out| {
            out.bytes(&t.time(i, |i| data_url::DataUrl::process(&i.s).unwrap().decode_to_vec().unwrap().0))
        }),
        bench("http_range.parse", "http-range-header", "1,000 headers", Input::texts(numbers(1000, 900).iter().map(|x| ["bytes=0-499", "bytes=-500", "bytes=9500-", "bytes=0-0,-1"].get(*x as usize % 5).map_or(format!("bytes={x}-{},{}-{}", x + 9, x + 100, x + 200), |s| s.to_string())).collect()), |i, t, out| {
            out.nums(t.time(i, |i| i.ss.iter().map(|s| http_range_header::parse_range_header(s).unwrap().validate(10000).unwrap()).collect::<Vec<_>>()).iter().flatten().flat_map(|r| [*r.start(), r.end() + 1]))
        }),
        bench("http_auth.parse", "http-auth", "500 headers", Input::texts((0..500).map(|k| format!("Digest realm=\"zone {k}\", qop=\"auth, auth-int\", algorithm=SHA-256, nonce=\"7ypf/xlj9XXwfDPEoM4URrv/xwf94BcCAzFZH4GiTo0v\", opaque=\"FQhe/qaU925kfnzjCev0ciny7QMkPqMAFRtzCUYo5tdS\", Basic realm=\"\\\"{k}\\\"\"")).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| http_auth::parse_challenges(s).unwrap()).collect::<Vec<_>>()).iter().flatten().flat_map(|c| c.params.iter().map(|(k, v)| format!("{k}={}", v.to_unescaped()))))
        }),
        bench("ini.parse", "rust-ini", "2,000 entries in 100 sections", Input::text((0..2000).map(|k| format!("{}{}_{k} = {}\n", if k % 20 == 0 { format!("\n; group {k}\n[part {}]\n", k / 20) } else { String::new() }, WORDS[k % 20], WORDS[20 + k % 20])).collect::<String>()), |i, t, out| {
            let mut text = vec![];
            t.time(i, |i| ini::Ini::load_from_str(&i.s).unwrap()).write_to(&mut text).unwrap();
            out.bytes(&text)
        }),
        bench("nested_query.parse", "serde_qs", "200 queries", queries(), |i, t, out| {
            use std::collections::BTreeMap;
            #[derive(serde::Deserialize, serde::Serialize)]
            struct Inner { b: Vec<String>, c: String }
            #[derive(serde::Deserialize, serde::Serialize)]
            struct Query { a: Inner, name: String, z: Vec<BTreeMap<String, String>> }
            out.texts(t.time(i, |i| i.ss.iter().map(|s| serde_qs::from_str::<Query>(s).unwrap()).collect::<Vec<_>>()).iter().map(|q| serde_json::to_string(q).unwrap()))
        }),
        bench("structured_fields.dictionary", "sfv", "500 headers", Input::texts((0..500).map(|k| format!("max-age={k}, private, sizes=(\"a\" \"b b\";n=1.5);wide, sum=:aGVsbG8gd29ybGQ=:;ok=?0, kind=text/html;q=0.{}", k % 9 + 1)).collect()), |i, t, out| {
            use sfv::{FieldType, Parser};
            out.texts(t.time(i, |i| i.ss.iter().map(|s| Parser::new(s).parse::<sfv::Dictionary>().unwrap()).collect::<Vec<_>>()).iter().map(|d| d.serialize().unwrap()))
        }),
        bench("rlp.decode", "rlp", "500 lists of 9 values", Input::bytes(rlp_data()), |i, t, out| out.bytes(&rlp::encode(&t.time(i, |i| rlp::decode::<Rlp>(&i.b).unwrap())))),
        bench("rlp.encode", "rlp", "500 lists of 9 values", Input::bytes(rlp_data()), |i, t, out| {
            let v: Rlp = rlp::decode(&i.b).unwrap();
            out.bytes(&t.time(&v, |v| rlp::encode(v)))
        }),
        bench("borsh.read", "borsh", "1,000 records", Input::bytes(borsh::to_vec(&records()).unwrap()), |i, t, out| out.bytes(&borsh::to_vec(&t.time(i, |i| borsh::from_slice::<Vec<Record>>(&i.b).unwrap())).unwrap())),
        bench("borsh.write", "borsh", "1,000 records", Input::bytes(borsh::to_vec(&records()).unwrap()), |i, t, out| {
            let v: Vec<Record> = borsh::from_slice(&i.b).unwrap();
            out.bytes(&t.time(&v, |v| borsh::to_vec(v).unwrap()))
        }),
        bench("scale.read", "parity-scale-codec", "1,000 records", Input::bytes(compacts().encode()), |i, t, out| out.bytes(&t.time(i, |i| <Vec<Compacts>>::decode_all(&mut &i.b[..]).unwrap()).encode())),
        bench("scale.write", "parity-scale-codec", "1,000 records", Input::bytes(compacts().encode()), |i, t, out| {
            let v = <Vec<Compacts>>::decode_all(&mut &i.b[..]).unwrap();
            out.bytes(&t.time(&v, |v| v.encode()))
        }),
        bench("bson.decode", "bson", "300 records", Input::bytes(document()), |i, t, out| out.bytes(&t.time(i, |i| bson::Document::from_reader(&i.b[..]).unwrap()).to_vec().unwrap())),
        bench("bson.encode", "bson", "300 records", Input::bytes(document()), |i, t, out| {
            let d = bson::Document::from_reader(&i.b[..]).unwrap();
            out.bytes(&t.time(&d, |d| d.to_vec().unwrap()))
        }),
        bench("multipart.parse", "multer", "10 files, 64 KiB in all", Input::bytes(form()), |i, t, out| {
            t.time(i, |i| now(async {
                let mut parts = multer::Multipart::new(futures_util::stream::iter([Ok::<_, std::io::Error>(i.b.clone())]), "edge");
                let mut all = vec![];
                while let Some(f) = parts.next_field().await.unwrap() {
                    let name = f.name().unwrap().to_string();
                    all.push((name, f.bytes().await.unwrap()));
                }
                all
            })).iter().for_each(|(name, data)| { out.text(name); out.bytes(data) })
        }),
        bench("mail.parse", "mailparse", "Text and an attachment, 100 KiB", Input::bytes(letter()), |i, t, out| {
            out.bytes(&t.time(i, |i| { let mut all = vec![]; bodies(&mailparse::parse_mail(&i.b).unwrap(), &mut all); all }))
        }),
        bench("iri.parse", "iri-string", "500 addresses, normalized", Input::texts((0..500).map(|k| format!("HTTPS://user@Example.COM:443/a/./b/../{}/%7e{k}?q=日本&x=%e6#top", WORDS[k % 40])).collect()), |i, t, out| {
            use iri_string::types::IriStr;
            out.texts(t.time(i, |i| i.ss.iter().map(|s| IriStr::new(s).unwrap().normalize().to_string()).collect::<Vec<_>>()))
        }),
        bench("plist.parse_xml", "plist", "300 records", Input::bytes(plist_xml()), |i, t, out| {
            let mut all = vec![];
            t.time(i, |i| plist::Value::from_reader_xml(&i.b[..]).unwrap()).to_writer_binary(&mut all).unwrap();
            out.bytes(&all)
        }),
        bench("plist.parse_binary", "plist", "300 records", Input::bytes(plist_binary()), |i, t, out| {
            let mut all = vec![];
            t.time(i, |i| plist::Value::from_reader(std::io::Cursor::new(&i.b)).unwrap()).to_writer_binary(&mut all).unwrap();
            out.bytes(&all)
        }),
        bench("plist.write_binary", "plist", "300 records", Input::bytes(plist_binary()), |i, t, out| {
            let v = plist::Value::from_reader(std::io::Cursor::new(&i.b)).unwrap();
            out.bytes(&t.time(&v, |v| { let mut all = vec![]; v.to_writer_binary(&mut all).unwrap(); all }))
        }),
        bench("ron.parse", "ron", "300 records", Input::text(ron_text()), |i, t, out| {
            out.text(&ron::to_string(&t.time(i, |i| ron::from_str::<ron::Value>(&i.s).unwrap())).unwrap())
        }),
        bench("ron.print", "ron", "300 records", Input::text(ron_text()), |i, t, out| {
            let v: ron::Value = ron::from_str(&i.s).unwrap();
            out.text(&t.time(&v, |v| ron::to_string(v).unwrap()))
        }),
    ]
}

fn rlp_data() -> Vec<u8> {
    let mut dice = Dice::new(33);
    let lists = (0..500).map(|_| Rlp::List((0..9).map(|k| Rlp::Bytes(noise([1, 5, 20, 32, 0, 8, 60, 32, 2][k] + dice.below(2)))).collect())).collect();
    rlp::encode(&Rlp::List(lists)).to_vec()
}
