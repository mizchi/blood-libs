//! crates/*_data.blood を作る。`just crates-tables` で、固定した版の crate の表から書き直す。
use std::collections::HashMap;
use std::fmt::Write as _;
use unicode_normalization::char as norm;

const DIGITS: &[u8; 64] = b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-";

/// crates/packed.blood の unpack の逆。
fn pack(xs: &[u64]) -> String {
    fn token(out: &mut String, mut n: u64) {
        while n >= 32 {
            out.push(DIGITS[32 + (n & 31) as usize] as char);
            n >>= 5;
        }
        out.push(DIGITS[n as usize] as char);
    }
    let mut out = String::new();
    let (mut last, mut i) = (0i64, 0);
    while i < xs.len() {
        let step = xs[i] as i64 - last;
        token(&mut out, step.unsigned_abs() << 2 | u64::from(step < 0) << 1);
        last = xs[i] as i64;
        i += 1;
        let run = xs[i..].iter().take_while(|&&x| { let same = x as i64 - last == step; if same { last = x as i64 } same }).count();
        if run > 0 {
            token(&mut out, (run as u64) << 1 | 1);
            i += run;
        }
    }
    out
}

struct File(String);

impl File {
    fn new(namespace: &str, source: &str) -> File {
        File(format!("// tests/crates/src/bin/tables.rs が {source} から作ったもの。手で直さない。\nnamespace {namespace}\n"))
    }
    /// `NAME: [ty; n]` を、詰めた文字列とそれを戻す関数で宣言する。
    fn table(&mut self, name: &str, ty: &str, xs: &[u64]) {
        let n = xs.len();
        let f = name.to_lowercase();
        let cast = if ty == "u64" { String::new() } else { format!(".to_{ty}()") };
        write!(self.0, "\npriv const {name}: [{ty}; {n}] = make_{f}()\npriv fn make_{f}() -> [{ty}; {n}] {{\n    let out: [{ty}; {n}] = [0; {n}]\n    playground.packed.unpack({name}_TEXT) {{ i, x => out[i] = x{cast} }}\n    out\n}}\npriv const {name}_TEXT: str = \"{}\"\n", pack(xs)).unwrap();
    }
    /// 128 項目ずつの塊に分け、同じ塊を共有する 2 段表。
    fn trie(&mut self, name: &str, ty: &str, xs: &[u64]) {
        let (mut index, mut blocks, mut seen) = (vec![], vec![], HashMap::new());
        for block in xs.chunks(128) {
            let mut block = block.to_vec();
            block.resize(128, 0);
            let next = seen.len() as u64;
            index.push(*seen.entry(block.clone()).or_insert_with(|| { blocks.extend(block); next }));
        }
        self.table(&format!("{name}_INDEX"), if seen.len() > 256 { "u16" } else { "u8" }, &index);
        self.table(&format!("{name}_BLOCKS"), ty, &blocks);
    }
    fn save(self, name: &str) {
        let path = format!("{}/../../crates/{name}_data.blood", env!("CARGO_MANIFEST_DIR"));
        std::fs::write(&path, &self.0).unwrap();
        println!("{name}: {} bytes", self.0.len());
    }
}

/// 末尾の、値が 0 の文字を切り落とす。
fn per_char(f: impl Fn(char) -> u64) -> Vec<u64> {
    let mut xs: Vec<u64> = (0..0x110000).map(|c| char::from_u32(c).map_or(0, &f)).collect();
    xs.truncate(xs.iter().rposition(|&x| x != 0).unwrap() + 1);
    xs
}

fn normalization() {
    let hangul = |c: char| ('\u{ac00}'..='\u{d7a3}').contains(&c);
    let seq = |c: char, compat: bool| {
        let mut out = vec![];
        let mut put = |d: char| out.push(d as u64 | (norm::canonical_combining_class(d) as u64) << 24);
        if compat { norm::decompose_compatible(c, &mut put) } else { norm::decompose_canonical(c, &mut put) }
        out
    };
    let mut pairs = vec![];
    for c in ('\0'..=char::MAX).filter(|&c| !hangul(c)) {
        let d: Vec<char> = seq(c, false).iter().map(|x| char::from_u32(*x as u32 & 0xffffff).unwrap()).collect();
        let Some((&b, rest)) = d.split_last() else { continue };
        let a = rest.iter().skip(1).try_fold(*rest.first().unwrap_or(&b), |a, &x| norm::compose(a, x));
        if a.is_some_and(|a| norm::compose(a, b) == Some(c)) {
            pairs.push((a.unwrap() as u64) << 21 | b as u64 | (c as u64) << 42);
        }
    }
    // 下位 42 ビットが組、その上が合成先。組の順に並べて二分探索する。
    pairs.sort_by_key(|p| p & ((1 << 42) - 1));
    let backward = |c: char| {
        matches!(c, '\u{1161}'..='\u{1175}' | '\u{11a8}'..='\u{11c2}') || pairs.iter().any(|p| p & 0x1fffff == c as u64)
    };
    let mut forms: Vec<u64> = vec![];
    let mut seen = HashMap::new();
    let mut value = HashMap::new();
    for c in ('\0'..=char::MAX).filter(|&c| !hangul(c)) {
        let (canon, compat) = (seq(c, false), seq(c, true));
        if compat != [c as u64 | (norm::canonical_combining_class(c) as u64) << 24] {
            let same = canon == compat;
            let mut form = vec![canon.len() as u64 | (compat.len() as u64) << 8 | (if same { 0 } else { canon.len() as u64 }) << 16
                | (norm::canonical_combining_class(c) as u64) << 24];
            form.extend(&canon);
            if !same { form.extend(&compat) }
            let at = *seen.entry(form.clone()).or_insert_with(|| { let at = forms.len(); forms.extend(form); at });
            value.insert(c, 512 + at as u64);
        } else {
            let v = norm::canonical_combining_class(c) as u64 | u64::from(backward(c)) << 8;
            if v != 0 { value.insert(c, v); }
        }
    }
    let mut f = File::new("playground.normalization", "unicode-normalization");
    f.trie("CHARS", "u16", &per_char(|c| value.get(&c).copied().unwrap_or(0)));
    f.table("FORMS", "u32", &forms);
    f.table("PAIRS", "u64", &pairs);
    println!("  Unicode {:?}, {} forms, {} pairs", unicode_normalization::UNICODE_VERSION, seen.len(), pairs.len());
    f.save("normalization");
}

/// 表を公開していない crate からは、ソースの `(開始, 終了, 種別)` の並びを読む。
fn source_of(krate: &str) -> std::path::PathBuf {
    let meta = std::process::Command::new(env!("CARGO")).args(["metadata", "--format-version", "1"]).output().unwrap();
    let meta: serde_json::Value = serde_json::from_slice(&meta.stdout).unwrap();
    let package = meta["packages"].as_array().unwrap().iter().find(|p| p["name"] == krate).unwrap();
    std::path::Path::new(package["manifest_path"].as_str().unwrap()).with_file_name("src").join("lib.rs")
}

fn ranges(krate: &str, table: &str) -> Vec<(usize, usize, String)> {
    let source: String = std::fs::read_to_string(source_of(krate).with_file_name("tables.rs")).unwrap().split_whitespace().collect();
    let body = source.split_once(&format!("const{table}:")).unwrap().1.split_once("=&[").unwrap().1.split_once("];").unwrap().0;
    body.split("),").filter(|entry| !entry.is_empty()).map(|entry| {
        let mut parts = entry.trim_start_matches('(').trim_end_matches(')').split(',');
        let mut code = || usize::from_str_radix(parts.next().unwrap().trim_matches('\'').trim_start_matches("\\u{").trim_end_matches('}'), 16).unwrap();
        (code(), code(), parts.next().unwrap().split_once('_').unwrap().1.to_string())
    }).collect()
}

/// 種別の番号は crates/segmentation.blood の定数と対にする。0 は Any。
const WORD: [&str; 19] = ["Any", "CR", "LF", "Newline", "Extend", "Format", "ZWJ", "ALetter", "Hebrew_Letter", "Numeric",
    "Katakana", "ExtendNumLet", "MidLetter", "MidNum", "MidNumLet", "Single_Quote", "Double_Quote", "Regional_Indicator", "WSegSpace"];
const SENTENCE: [&str; 15] = ["Any", "CR", "LF", "Sep", "Extend", "Format", "Sp", "Lower", "Upper", "OLetter", "Numeric",
    "ATerm", "STerm", "SContinue", "Close"];

fn segmentation() {
    let mut xs = vec![0u64; 0x110000];
    let mut mark = |table: &str, value: &dyn Fn(&str) -> u64| {
        for (from, to, kind) in ranges("unicode-segmentation", table) {
            xs[from..=to].iter_mut().for_each(|x| *x |= value(&kind));
        }
    };
    let number = |names: &[&str], kind: &str| names.iter().position(|n| *n == kind).unwrap() as u64;
    mark("word_cat_table", &|kind| number(&WORD, kind));
    mark("emoji_cat_table", &|kind| u64::from(kind == "Extended_Pictographic") << 5);
    mark("sentence_cat_table", &|kind| number(&SENTENCE, kind) << 8);
    let mut f = File::new("playground.segmentation", "unicode-segmentation");
    f.trie("KINDS", "u16", &per_char(|c| xs[c as usize]));
    f.save("segmentation");
}

/// crc-catalog の名前と定義。幅が 64 ビットを超える 1 件は u64 で計算できないので除く。
fn crc() {
    let source = std::fs::read_to_string(source_of("crc-catalog").with_file_name("algorithm.rs")).unwrap();
    let mut f = File::new("playground.crc", "crc-catalog");
    f.0 += "\n/// The algorithm registered under a RevEng catalogue name.\npub fn catalogue(name: str) -> Option<Algorithm> {\n    match name {\n";
    for entry in source.split("/// # [`").skip(1) {
        let name = entry.split('`').next().unwrap();
        let field = |key: &str| entry.rsplit_once(&format!("    {key}: ")).unwrap().1.split(',').next().unwrap().to_string();
        if field("width").parse::<u32>().unwrap() > 64 { continue }
        let fields: Vec<String> = ["width", "poly", "init", "refin", "refout", "xorout"].iter().map(|k| format!("{k}: {}", field(k))).collect();
        writeln!(f.0, "        \"{name}\" => .Some(Algorithm {{ {} }})", fields.join(", ")).unwrap();
    }
    f.0 += "        _ => .None\n    }\n}\n";
    f.save("crc");
}

fn main() {
    crc();
    segmentation();
    normalization();
}
