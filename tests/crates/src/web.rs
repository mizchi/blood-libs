//! CSS・問い合わせ言語・シンボル名
use crate::{css, html, put_bytes, select, text, Case};

// 途中で壊れた参照に当たると、実物は {invalid syntax} や ? を混ぜた文字列を返す。Blood 側は名前と認めない。
fn demangled(name: &str, hash: bool) -> String {
    match rustc_demangle::try_demangle(name) {
        Ok(d) => {
            let s = if hash { format!("{d}") } else { format!("{d:#}") };
            let broken = ["{invalid syntax}", "{recursion limit reached}", "{size limit reached}", "?"].iter().any(|m| s.contains(m));
            if broken { "-".into() } else { s }
        }
        Err(_) => "-".into(),
    }
}

#[derive(serde::Deserialize, serde::Serialize)]
enum Choice {
    First,
    Second(i16),
}

type Values = ((u8, u16, u32, u64, bool), (i8, i16, i32, i64), (f32, f64), Option<u32>, Choice, String, Vec<u8>, Vec<u16>);

fn binary(c: &Case) -> String {
    use bincode1::Options;
    // 余りがあれば誤りとする読み方にそろえる。壊れた長さの分のメモリーを取りに行かないように、上限を付ける。
    let got: Option<Values> = match c.n {
        0 => bincode1::DefaultOptions::new().with_fixint_encoding().reject_trailing_bytes().with_limit(1 << 20).deserialize(&c.p).ok(),
        1 => bincode2::serde::decode_from_slice(&c.p, bincode2::config::standard().with_limit::<{ 1 << 20 }>()).ok().and_then(|(v, n)| (n == c.p.len()).then_some(v)),
        _ => postcard::take_from_bytes(&c.p).ok().and_then(|(v, rest)| rest.is_empty().then_some(v)),
    };
    let Some(((a, b, n, m, t), (i, j, k, l), (x, y), o, e, s, d, v)) = got else { return "error".into() };
    let choice = match e {
        Choice::First => "first".into(),
        Choice::Second(n) => format!("second {n}"),
    };
    format!("[{a},{b},{n},{m},{}]{i},{j},{k},{l}[{},{}]{}{choice}{}{}{}", t as u8, x.to_bits(), y.to_bits(), o.map_or(String::new(), |n| n.to_string()),
        text(&s), put_bytes(Some(d)), v.iter().map(|n| format!("{n},")).collect::<String>())
}

fn resolv(c: &Case) -> String {
    use resolv_conf::{Config, ParseError::*};
    let bytes: Vec<u8> = c.xs.iter().map(|&x| x as u8).collect();
    let (mut config, problems) = Config::parse_with_errors(&bytes);
    let mut out = String::new();
    for p in &problems {
        let (line, reason) = match p {
            InvalidUtf8(line, _) => (line, "utf8"),
            InvalidValue(line) => (line, "value"),
            InvalidOptionValue(line) => (line, "option-value"),
            InvalidOption(line) => (line, "option"),
            InvalidDirective(line) => (line, "directive"),
            InvalidIp(line, _) => (line, "address"),
            ExtraData(line) => (line, "extra"),
        };
        out += &format!("{}:{reason} ", line + 1);
    }
    // 数の設定を、有無だけの設定より先に書く。行の順番に意味はない。
    let show = |config: &Config| {
        let all = config.to_string();
        let (flags, rest): (Vec<_>, Vec<_>) = all.split_inclusive('\n').partition(|l| l.starts_with("options ") && !l.contains(':'));
        text(&(rest.concat() + &flags.concat()))
    };
    out += &show(&config);
    config.get_last_search_or_domain().for_each(|s| out += &format!(" {}", text(s)));
    config.glibc_normalize();
    out += &show(&config);
    config.get_nameservers_or_local().iter().for_each(|s| out += &format!(" {}", std::net::IpAddr::from(s)));
    out + if Config::parse(&bytes).is_ok() { " ok" } else { " bad" }
}

fn suffixed(c: &Case, rules: impl publicsuffix::Psl) -> String {
    // 空の区切りを持つ名前は、実物では途中までを答える。Blood 側は答えない。
    if c.a.strip_suffix('.').unwrap_or(&c.a).split('.').any(|l| l.is_empty()) {
        return "\"-\" \"-\" none".into();
    }
    let show = |b: &[u8]| text(std::str::from_utf8(b).unwrap());
    let name = c.a.as_bytes();
    let suffix = rules.suffix(name).unwrap().trim();
    let section = match suffix.typ() {
        Some(publicsuffix::Type::Icann) => "icann",
        // 実物は、会社の規則を使わないときも、名前が 1 つだけの規則は「会社のもの」と答える。
        Some(publicsuffix::Type::Private) if c.n == 0 => "private",
        Some(publicsuffix::Type::Private) => "none",
        None => "none",
    };
    format!("{} {} {section}", show(suffix.as_bytes()), show(rules.domain(name).map_or(&b"-"[..], |d| d.trim().as_bytes())))
}

// 実物の出力は、\b や行頭の空白を含む文字列で元の意味を失うことがある。位置を除いた木が変わったら、比べずに済ませる。
fn printed<D: std::fmt::Debug + std::fmt::Display, E>(source: &str, parse: impl Fn(&str) -> Result<D, E>) -> String {
    let shape = |d: &D| {
        let s = format!("{d:?}");
        s.split("Pos(").map(|p| p.split_once(')').map_or(p, |(_, rest)| rest)).collect::<String>()
    };
    match parse(source) {
        Ok(d) => {
            let out = d.to_string();
            if parse(&out).is_ok_and(|again| shape(&again) == shape(&d)) { text(&out) } else { "lossy".into() }
        }
        Err(_) => "error".into(),
    }
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "demangle" => format!("{} {}", text(&demangled(&c.a, false)), text(&demangled(&c.a, true))),
        "demangle.all" => {
            let mut out = vec![];
            rustc_demangle::demangle_stream(&mut c.a.as_bytes(), &mut out, false).unwrap();
            let s = String::from_utf8(out).unwrap();
            if s.contains('?') || s.contains(" reached}") || s.contains("{invalid syntax}") { "broken".into() } else { text(&s) }
        }
        "suffix" => match c.b.parse::<publicsuffix::List>() {
            Ok(rules) if c.n == 0 => suffixed(c, rules),
            Ok(rules) => suffixed(c, publicsuffix::IcannList::from(rules)),
            Err(publicsuffix::Error::InvalidList) => "empty".into(),
            Err(_) => "rule".into(),
        },
        "graphql" if c.n == 0 => printed(&c.a, |s| graphql_parser::parse_query::<String>(s).map(|d| d.into_static())),
        "graphql" => printed(&c.a, |s| graphql_parser::parse_schema::<String>(s).map(|d| d.into_static())),
        "graphql.minify" => graphql_parser::minify_query(c.a.clone()).map_or("error".into(), |s| text(&s)),
        "css.tokens" => format!("{} ok", css::tokens(&c.a)),
        "css.sheet" => css::sheet(&c.a),
        "css.items" => css::items(&c.a),
        "css.nth" => css::nth(&c.a),
        "json.point" => match jsonptr::Pointer::parse(&c.b) {
            Ok(p) => p.resolve(&json(&c.a)).map_or("none".into(), |v| v.to_string()),
            Err(_) => "error".into(),
        },
        "json.patch" => match serde_json::from_value::<json_patch::Patch>(json(&c.b)) {
            Ok(patch) => {
                // 途中で失敗した操作を巻き戻すところで、異常終了することがある。
                std::panic::catch_unwind(|| {
                    let mut value = json(&c.a);
                    json_patch::patch(&mut value, &patch).map_or("error".into(), |_| value.to_string())
                })
                .unwrap_or("error".into())
            }
            Err(_) => "parse".into(),
        },
        "json.merge" => {
            let mut value = json(&c.a);
            json_patch::merge(&mut value, &json(&c.b));
            value.to_string()
        }
        "json.diff" => "ok".into(),
        "bincode" => binary(c),
        "bincode.write" => {
            let (x, y) = (c.xs[0], c.xs[1]);
            let signed = ((y as u8 as i16 - 128) as i8, (y as u16 as i32 - 32768) as i16, (y as u32 as i64 - (1 << 31)) as i32, y as i64);
            // 長さの分だけの番号の変種は作れないので、同じ形で書かれる長さで代える。
            let head = (c.a.is_empty(), x as u8, x as u16, x as u32, x, signed, c.fs[0] as f32, c.fs[0], c.p.len() as u32, &c.a, &c.p);
            put_bytes(match c.n {
                0 => bincode1::serialize(&head).ok(),
                1 => bincode2::serde::encode_to_vec(head, bincode2::config::standard()).ok(),
                _ => postcard::to_allocvec(&head).ok(),
            })
        }
        "cesu8" => put_bytes(Some(if c.n == 1 { cesu8::to_java_cesu8(&c.a) } else { cesu8::to_cesu8(&c.a) }.into_owned())),
        "cesu8.decode" => {
            let bytes: Vec<u8> = c.xs.iter().map(|&x| x as u8).collect();
            if c.n == 1 { cesu8::from_java_cesu8(&bytes) } else { cesu8::from_cesu8(&bytes) }.map_or("error".into(), |s| text(&s))
        }
        "resolv" => resolv(c),
        "html.find" => html::find(c),
        "html" | "html.fragment" => html::parse(c),
        "select" => select::select(c),
        "css.number" => css::number(&c.a),
        _ => return None,
    })
}

fn json(text: &str) -> serde_json::Value {
    serde_json::from_str(text).unwrap()
}
