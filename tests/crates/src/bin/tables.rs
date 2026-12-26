//! pkgs/*/*_data.blood を作る。`just crates-tables` で、固定した版の crate の表から書き直す。
use std::collections::HashMap;
use std::fmt::Write as _;
use unicode_normalization::char as norm;
use unicode_segmentation::UnicodeSegmentation;

const DIGITS: &[u8; 64] = b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-";

/// pkgs/packed/packed.blood の unpack の逆。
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
        write!(self.0, "\npriv const {name}: [{ty}; {n}] = make_{f}()\npriv fn make_{f}() -> [{ty}; {n}] {{\n    let out: [{ty}; {n}] = [0; {n}]\n    packed.unpack({name}_TEXT) {{ i, x => out[i] = x{cast} }}\n    out\n}}\npriv const {name}_TEXT: str = \"{}\"\n", pack(xs)).unwrap();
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
    /// 文字列の一覧を、タブで区切った 1 つの文字列と、それぞれの始まりの位置で持つ。
    fn words(&mut self, name: &str, words: &[&str]) {
        let (n, f) = (words.len() + 1, name.to_lowercase());
        assert!(words.iter().all(|w| !w.contains('\t')));
        let text: String = words.iter().map(|w| format!("{w}\t")).collect();
        write!(self.0, "\npriv const {name}: str = \"{}\"\npriv const {name}_STARTS: [u32; {n}] = make_{f}_starts()\npriv fn make_{f}_starts() -> [u32; {n}] {{\n    let out: [u32; {n}] = [0; {n}]\n    let k: u64 = 1\n    let bytes: [u8] = {name}\n    for i in 0..bytes.len() {{ if bytes[i] == '\\t' {{ out[k] = i.to_u32() + 1; k += 1 }} }}\n    out\n}}\n", literal(&text)).unwrap();
    }
    fn save(self, name: &str) {
        let path = format!("{}/../../pkgs/{name}/{name}_data.blood", env!("CARGO_MANIFEST_DIR"));
        std::fs::write(&path, &self.0).unwrap();
        println!("{name}: {} bytes", self.0.len());
    }
}

fn literal(s: &str) -> String {
    s.replace('\\', "\\\\").replace('"', "\\\"").replace('$', "$$").replace('\n', "\\n").replace('\t', "\\t")
}

/// 末尾の、値が 0 の文字を切り落とす。
fn per_char(mut f: impl FnMut(char) -> u64) -> Vec<u64> {
    let mut xs: Vec<u64> = (0..0x110000).map(|c| char::from_u32(c).map_or(0, &mut f)).collect();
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
    let mut f = File::new("normalization", "unicode-normalization");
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

/// 種別の番号は pkgs/segmentation/segmentation.blood の定数と対にする。0 は Any。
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
    // 1 文字だけの文字列が語として残るのは、文字か数字のとき。
    for c in '\0'..=char::MAX {
        if c.to_string().unicode_words().next().is_some() { xs[c as usize] |= 1 << 6 }
    }
    let mut f = File::new("segmentation", "unicode-segmentation");
    f.trie("KINDS", "u16", &per_char(|c| xs[c as usize]));
    f.save("segmentation");
}

/// crc-catalog の名前と定義。幅が 64 ビットを超える 1 件は u64 で計算できないので除く。
/// unicode-bidi の分類(L を 0 とする番号)と、対になる括弧(文字 << 32 | 正規化した開き括弧 << 1 | 開きなら 1)。
fn bidi() {
    use unicode_bidi::{BidiClass::*, BidiDataSource, HardcodedBidiData};
    const CLASSES: [unicode_bidi::BidiClass; 23] = [L, R, AL, EN, ES, ET, AN, CS, NSM, BN, B, S, WS, ON, LRE, LRO, RLE, RLO, PDF, LRI, RLI, FSI, PDI];
    let mut f = File::new("bidi", "unicode-bidi");
    f.trie("CLASSES", "u8", &per_char(|c| CLASSES.iter().position(|k| *k == unicode_bidi::bidi_class(c)).unwrap() as u64));
    let brackets: Vec<u64> = ('\0'..=char::MAX).filter_map(|c| {
        let found = HardcodedBidiData.bidi_matched_opening_bracket(c)?;
        Some((c as u64) << 32 | (found.opening as u64) << 1 | u64::from(found.is_open))
    }).collect();
    f.table("BRACKETS", "u64", &brackets);
    f.save("bidi");
}

/// 2 文字以上に開く大文字小文字の畳み込み。1 文字どうしの対応は std.text.fold_char が持つ。
fn caseless() {
    let full: Vec<(u64, Vec<u64>)> = ('\0'..=char::MAX).filter_map(|c| {
        let folded: Vec<u64> = caseless::default_case_fold_str(&c.to_string()).chars().map(u64::from).collect();
        (folded.len() > 1).then_some((c as u64, folded))
    }).collect();
    let mut f = File::new("caseless", "caseless");
    f.table("KEYS", "u32", &full.iter().map(|x| x.0).collect::<Vec<_>>());
    f.table("FOLDED", "u64", &full.iter().map(|x| x.1.iter().rev().fold(0, |n, c| n << 21 | c)).collect::<Vec<_>>());
    f.save("caseless");
}

/// 識別子としての種別(1 から)に、無視してよい文字の 16 と、文字体系をまたいで紛らわしい文字の 32 を足す。
fn security() {
    use unicode_security::{general_security_profile::IdentifierType::{self, *}, is_potential_mixed_script_confusable_char, skeleton, GeneralSecurityProfile};
    const TYPES: [IdentifierType; 12] = [
        Not_Character, Deprecated, Default_Ignorable, Not_NFKC, Not_XID, Exclusion, Obsolete, Technical, Uncommon_Use, Limited_Use, Inclusion, Recommended,
    ];
    let mut f = File::new("security", "unicode-security");
    f.trie("KINDS", "u8", &per_char(|c| {
        let kind = c.identifier_type().map_or(0, |t| TYPES.iter().position(|x| *x == t).unwrap() as u64 + 1);
        assert_eq!(c.identifier_allowed(), kind > 10);
        kind | u64::from(skeleton(&c.to_string()).next().is_none()) << 4 | u64::from(is_potential_mixed_script_confusable_char(c)) << 5
    }));
    // 分解してから引くので、分解される文字の行は要らない。
    let mut forms = vec![0u64];
    let mut seen = HashMap::new();
    f.trie("LOOKS", "u16", &per_char(|c| {
        let looks: Vec<u64> = skeleton(&c.to_string()).map(u64::from).collect();
        let mut decomposed = false;
        norm::decompose_canonical(c, |d| decomposed |= d != c);
        if decomposed || looks.is_empty() || looks == [c as u64] { return 0 }
        *seen.entry(looks.clone()).or_insert_with(|| { let at = forms.len(); forms.push(looks.len() as u64); forms.extend(looks); at as u64 })
    }));
    f.table("FORMS", "u32", &forms);
    f.save("security");
}

/// UAX #14 の分類。下位 6 ビットは下の表の番号(規則 LB1 は済ませる)、上は規則が見る別の性質。
fn linebreak() {
    use icu_properties::{props::*, CodePointMapData, CodePointSetData, PropertyNamesShort};
    const CLASSES: [&str; 44] = [
        "AL", "BK", "CR", "LF", "NL", "SP", "ZW", "WJ", "GL", "CM", "ZWJ", "BA", "HY", "HH", "NS", "BB", "B2", "CB", "CL", "CP", "EX", "IN",
        "IS", "OP", "QU", "SY", "NU", "PO", "PR", "HL", "ID", "EB", "EM", "JL", "JV", "JT", "H2", "H3", "RI", "AP", "AK", "AS", "VF", "VI",
    ];
    let breaks = CodePointMapData::<LineBreak>::new();
    let names = PropertyNamesShort::<LineBreak>::new();
    let category = CodePointMapData::<GeneralCategory>::new();
    let width = CodePointMapData::<EastAsianWidth>::new();
    let pictures = CodePointSetData::new::<ExtendedPictographic>();
    let mut f = File::new("linebreak", "icu_properties");
    f.trie("CLASSES", "u16", &per_char(|c| {
        let kind = category.get(c);
        let name = match names.get(breaks.get(c)).unwrap() {
            "AI" | "SG" | "XX" => "AL",
            "SA" if matches!(kind, GeneralCategory::NonspacingMark | GeneralCategory::SpacingMark) => "CM",
            "SA" => "AL",
            "CJ" => "NS",
            name => name,
        };
        let flags = [
            matches!(width.get(c), EastAsianWidth::Fullwidth | EastAsianWidth::Wide | EastAsianWidth::Halfwidth),
            kind == GeneralCategory::InitialPunctuation,
            kind == GeneralCategory::FinalPunctuation,
            pictures.contains(c) && kind == GeneralCategory::Unassigned,
            c == '\u{25cc}',
        ];
        let class = CLASSES.iter().position(|n| *n == name).unwrap_or_else(|| panic!("{name}"));
        flags.iter().enumerate().fold(class as u64, |x, (i, &on)| x | u64::from(on) << (6 + i))
    }));
    f.save("linebreak");
}

fn crc() {
    let source = std::fs::read_to_string(source_of("crc-catalog").with_file_name("algorithm.rs")).unwrap();
    let mut f = File::new("crc", "crc-catalog");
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

/// 2 バイト文字を、WHATWG の索引の番号順に並べた表。0 は未定義。
fn pairs(encoding: &'static encoding_rs::Encoding, rows: u64, columns: u64, bytes: impl Fn(u64, u64) -> Vec<u8>) -> Vec<u64> {
    (0..rows * columns).map(|p| {
        let bytes = bytes(p / columns, p % columns);
        let (text, bad) = encoding.decode_without_bom_handling(&bytes);
        let mut chars = text.chars();
        match (bad, chars.next(), chars.next()) { (false, Some(c), None) => c as u64, _ => 0 }
    }).collect()
}

/// 符号化の表。値は出力の 1、2 バイト。それより長い形と、書けない文字は 0。
fn encoded(encoding: &'static encoding_rs::Encoding) -> Vec<u64> {
    per_char(|c| {
        let mut buf = [0; 4];
        let (bytes, _, bad) = encoding.encode(c.encode_utf8(&mut buf));
        if bad || bytes.len() > 2 || c < '\u{80}' { 0 } else { bytes.iter().fold(0, |n, b| n << 8 | *b as u64) }
    })
}

fn encodings() {
    use encoding_rs::*;
    let mut f = File::new("encoding", "encoding_rs");

    // 索引 jis0208。外字の領域は計算で出せるので空けておく。
    let sjis = |r: u64, c: u64| vec![(if r < 0x1f { 0x81 } else { 0xc1 } + r) as u8, (if c < 0x3f { 0x40 } else { 0x41 } + c) as u8];
    let mut jis = pairs(SHIFT_JIS, 60, 188, sjis);
    jis.iter_mut().for_each(|c| if (0xe000..0xe758).contains(c) { *c = 0 });
    f.table("JIS0208", "u16", &jis);
    f.table("JIS0212", "u16", &pairs(EUC_JP, 94, 94, |r, c| vec![0x8f, 0xa1 + r as u8, 0xa1 + c as u8]));
    f.table("KOREAN", "u16", &pairs(EUC_KR, 126, 190, |r, c| vec![0x81 + r as u8, 0x41 + c as u8]));
    f.table("CHINESE", "u16", &pairs(GB18030, 126, 190, |r, c| vec![0x81 + r as u8, (if c < 0x3f { 0x40 } else { 0x41 } + c) as u8]));
    f.table("BIG5", "u32", &pairs(BIG5, 126, 157, |r, c| vec![0x81 + r as u8, (if c < 0x3f { 0x40 } else { 0x62 } + c) as u8]));
    for (name, encoding) in [("SHIFT_JIS_OUT", SHIFT_JIS), ("EUC_JP_OUT", EUC_JP), ("KOREAN_OUT", EUC_KR), ("CHINESE_OUT", GB18030), ("BIG5_OUT", BIG5)] {
        f.trie(name, "u16", &encoded(encoding));
    }
    // ISO-2022-JP は半角カナを全角にして書く。
    f.table("KATAKANA_OUT", "u16", &('\u{ff61}'..='\u{ff9f}').map(|c| {
        let bytes = ISO_2022_JP.encode(&c.to_string()).0.into_owned();
        u64::from(bytes[3]) << 8 | u64::from(bytes[4])
    }).collect::<Vec<_>>());

    // gb18030 の 4 バイト文字。番号と文字の差が一定の区間を、始まりの番号 << 32 | 文字 で並べる。
    let mut ranges: Vec<u64> = vec![];
    let mut last = 0;
    for p in 0..39420u64 {
        let bytes = [0x81 + p / 12600, 0x30 + p / 1260 % 10, 0x81 + p / 10 % 126, 0x30 + p % 10].map(|b| b as u8);
        let c = GB18030.decode_without_bom_handling(&bytes).0.chars().next().unwrap() as u64;
        if p == 0 || c != last + 1 { ranges.push(p << 32 | c) }
        last = c;
    }
    f.table("FOUR_BYTES", "u64", &ranges);

    // 名前と別名。1 バイト系は上半分の 128 文字を並べる。
    let source = std::fs::read_to_string(source_of("encoding_rs")).unwrap();
    let body = source.split_once("static LABELS_SORTED").unwrap().1.split_once("= [").unwrap().1.split_once("];").unwrap().0;
    let labels: Vec<&str> = body.split('"').skip(1).step_by(2).collect();
    let (mut single, mut names) = (vec![], vec![]);
    let mut table = String::from("\n/// The encoding a label such as `sjis` or `latin1` stands for on the web, in lower case.\npriv fn labelled(label: str) -> Option<Encoding> {\n    match label {\n");
    let mut seen: Vec<(&str, String, Vec<&str>)> = vec![];
    for label in &labels {
        let encoding = Encoding::for_label(label.as_bytes()).unwrap();
        if let Some(entry) = seen.iter_mut().find(|e| e.0 == encoding.name()) { entry.2.push(label); continue }
        let variant = match encoding.name() {
            "UTF-8" => "Utf8", "UTF-16LE" => "Utf16Le", "UTF-16BE" => "Utf16Be", "Shift_JIS" => "ShiftJis", "EUC-JP" => "EucJp",
            "ISO-2022-JP" => "Iso2022Jp", "EUC-KR" => "EucKr", "GBK" => "Gbk", "gb18030" => "Gb18030", "Big5" => "Big5", "replacement" => "Replacement",
            name => {
                single.extend((0x80..=0xffu8).map(|b| match encoding.decode_without_bom_handling(&[b]) { (_, true) => 0, (s, _) => s.chars().next().unwrap() as u64 }));
                names.push(name);
                &format!("Single {{ table: {} }}", names.len() - 1)
            }
        };
        seen.push((encoding.name(), variant.to_string(), vec![label]));
    }
    for (_, variant, labels) in &seen { writeln!(table, "        \"{}\" => .Some(.{variant})", labels.join("\" | \"")).unwrap() }
    f.0 += &(table + "        _ => .None\n    }\n}\n");
    write!(f.0, "\npriv const SINGLE_NAMES: [str; {}] = {names:?}\n", names.len()).unwrap();
    f.table("SINGLE", "u16", &single);
    println!("  {} labels, {} encodings, {} single-byte, {} ranges", labels.len(), seen.len(), names.len(), ranges.len());
    f.save("encoding");
}

/// 文字の性質。分類は unicode-properties、識別子は unicode-ident、用字系は unicode-script から。
fn ucd() {
    use unicode_properties::{GeneralCategory::*, UnicodeGeneralCategory};
    use unicode_script::{Script, UnicodeScript};
    const CATEGORIES: [unicode_properties::GeneralCategory; 30] = [
        Unassigned, UppercaseLetter, LowercaseLetter, TitlecaseLetter, ModifierLetter, OtherLetter, NonspacingMark, SpacingMark,
        EnclosingMark, DecimalNumber, LetterNumber, OtherNumber, ConnectorPunctuation, DashPunctuation, OpenPunctuation, ClosePunctuation,
        InitialPunctuation, FinalPunctuation, OtherPunctuation, MathSymbol, CurrencySymbol, ModifierSymbol, OtherSymbol, SpaceSeparator,
        LineSeparator, ParagraphSeparator, Control, Format, Surrogate, PrivateUse,
    ];
    let mut scripts: Vec<Script> = ('\0'..=char::MAX).map(|c| c.script()).collect();
    scripts.sort_by_key(|s| (*s != Script::Unknown, s.full_name()));
    scripts.dedup();
    let id = |s: Script| scripts.iter().position(|x| *x == s).unwrap() as u64;
    let (mut lists, mut seen) = (vec![0u64], HashMap::new());
    let mut f = File::new("ucd", "unicode-properties・unicode-ident・unicode-script");
    let mut chars = per_char(|c| {
        let mut set: Vec<u64> = c.script_extension().iter().map(id).collect();
        set.sort();
        let at = if set == [id(c.script())] { 0 } else {
            *seen.entry(set.clone()).or_insert_with(|| { let at = lists.len() as u64; lists.push(set.len() as u64); lists.extend(&set); at })
        };
        let kind = CATEGORIES.iter().position(|k| *k == c.general_category()).unwrap() as u64;
        kind | u64::from(unicode_ident::is_xid_start(c)) << 5 | u64::from(unicode_ident::is_xid_continue(c)) << 6 | id(c.script()) << 7 | at << 16
    });
    // サロゲートは char にならない。
    chars[0xd800..0xe000].fill(28);
    f.trie("CHARS", "u32", &chars);
    f.table("EXTENSIONS", "u8", &lists);
    let n = scripts.len();
    let variant = |s: &Script| s.full_name().replace('_', "");
    let list = |g: &dyn Fn(&Script) -> String| scripts.iter().map(g).collect::<Vec<_>>().join(", ");
    writeln!(f.0, "\n@derive(Copy, Eq, Show)\npub enum Script {{ {} }}", list(&variant)).unwrap();
    writeln!(f.0, "\npriv const SCRIPTS: [Script; {n}] = [{}]", list(&|s| format!(".{}", variant(s)))).unwrap();
    writeln!(f.0, "\npriv const SCRIPT_NAMES: [str; {n}] = [{}]", list(&|s| format!("\"{}\"", s.full_name()))).unwrap();
    writeln!(f.0, "\npriv const SCRIPT_CODES: [str; {n}] = [{}]", list(&|s| format!("\"{}\"", s.short_name()))).unwrap();
    println!("  Unicode {:?}, {n} scripts", unicode_script::UNICODE_VERSION);
    f.save("ucd");
}

fn stringprep() {
    use stringprep::tables::*;
    let mut folds = vec![];
    let chars = per_char(|c| {
        let flags = [
            unassigned_code_point(c),
            commonly_mapped_to_nothing(c),
            non_ascii_space_character(c),
            non_ascii_control_character(c) || private_use(c) || non_character_code_point(c) || surrogate_code(c) || inappropriate_for_plain_text(c)
                || inappropriate_for_canonical_representation(c) || change_display_properties_or_deprecated(c) || tagging_character(c),
            private_use(c) || non_character_code_point(c) || surrogate_code(c),
            bidi_r_or_al(c),
            bidi_l(c),
            x520_mapped_to_nothing(c),
            x520_mapped_to_space(c),
        ];
        let folded: Vec<u64> = case_fold_for_nfkc(c).map(u64::from).collect();
        let fold = if folded == [c as u64] { 0 } else {
            // 位置 0 は「変わらない」と区別できないので使わない。
            if folds.is_empty() { folds.push(0) }
            let at = folds.len();
            folds.extend(&folded);
            (at as u64) << 2 | (folded.len() as u64 - 1)
        };
        flags.iter().enumerate().fold(fold << 9, |x, (i, &on)| x | u64::from(on) << i)
    });
    let mut f = File::new("stringprep", "stringprep");
    f.trie("CHARS", "u32", &chars);
    f.table("FOLDS", "u32", &folds);
    f.save("stringprep");
}

/// 実体参照の名前と文字。`名前=16 進の符号位置` を空白で区切って並べる。2 文字になるものは + でつなぐ。
fn html() {
    let mut names: Vec<(&str, u32, u32)> = html5ever::data::NAMED_ENTITIES.entries().filter(|(_, c)| c.0 != 0).map(|(name, &(a, b))| (*name, a, b)).collect();
    names.sort();
    let list: Vec<String> = names.iter().map(|(name, a, b)| if *b == 0 { format!("{name}={a:x}") } else { format!("{name}={a:x}+{b:x}") }).collect();
    let mut f = File::new("html_parser", "html5ever");
    writeln!(f.0, "\npriv const ENTITIES: Map<str, str> = entities(\"{}\")", list.join(" ")).unwrap();
    println!("  {} names", names.len());
    f.save("html_parser");
}

fn deunicode() {
    let mut words: Vec<&str> = vec![];
    let mut ids = HashMap::new();
    let mut f = File::new("deunicode", "deunicode");
    let table = per_char(|c| {
        // ハングルは字母から組み立てる。
        if ('\u{ac00}'..='\u{d7a3}').contains(&c) { return 0 }
        deunicode::deunicode_char(c).map_or(0, |w| *ids.entry(w).or_insert_with(|| { words.push(w); words.len() as u64 }))
    });
    f.trie("CHARS", "u16", &table);
    f.words("WORDS", &words);
    f.save("deunicode");
}

fn num_format() {
    use num_format::{Grouping, Locale};
    let mut rows: Vec<([&str; 3], u8, String)> = vec![];
    for name in Locale::available_names() {
        let l = Locale::from_name(name).unwrap();
        let signs = [l.separator(), l.decimal(), l.minus_sign()];
        let grouping = match l.grouping() { Grouping::Standard => 3, Grouping::Indian => 2, Grouping::Posix => 0 };
        match rows.iter_mut().find(|r| r.0 == signs && r.1 == grouping) {
            Some(r) => { r.2.push_str(name); r.2.push(' ') }
            None => rows.push((signs, grouping, format!(" {name} "))),
        }
    }
    let mut f = File::new("num_format", "num-format");
    write!(f.0, "\npriv const LOCALES: [(str, str, str, u8, str); {}] = [\n", rows.len()).unwrap();
    for (signs, grouping, names) in &rows {
        let signs: Vec<String> = signs.iter().map(|s| format!("\"{}\"", s.escape_default())).collect();
        writeln!(f.0, "    ({}, {grouping}, \"{names}\")", signs.join(", ")).unwrap();
    }
    f.0 += "]\n";
    f.save("num_format");
}

fn spdx() {
    use spdx::identifiers::{EXCEPTIONS, LICENSES};
    let mut f = File::new("spdx", "spdx");
    let mut licenses: Vec<_> = LICENSES.iter().collect();
    licenses.sort_by_key(|l| l.name.to_ascii_lowercase());
    write!(f.0, "\n// 大文字と小文字を区別しない順。旗は下から FSF, OSI, 廃止, コピーレフト, GNU。\npriv const LICENSES: [(str, str, u8); {}] = [\n", licenses.len()).unwrap();
    for l in licenses { writeln!(f.0, "    (\"{}\", \"{}\", {}),", l.name, l.full_name.replace('"', "\\\""), l.flags).unwrap() }
    let mut names: Vec<_> = EXCEPTIONS.iter().map(|e| e.name).collect();
    names.sort_by_key(|n| n.to_ascii_lowercase());
    write!(f.0, "]\n\npriv const EXCEPTIONS: [str; {}] = [\n", names.len()).unwrap();
    for n in names { writeln!(f.0, "    \"{n}\",").unwrap() }
    f.0 += "]\n";
    f.save("spdx");
}

fn terminfo() {
    let source = std::fs::read_to_string(source_of("terminfo").parent().unwrap().with_file_name("build.rs")).unwrap();
    let words = |name: &str| -> Vec<String> {
        let body = source.split_once(&format!("const {name}: ")).unwrap().1.split_once("= &[").unwrap().1.split_once("];").unwrap().0;
        body.split('"').skip(1).step_by(2).map(String::from).collect()
    };
    // termcap から来た名前は、本物の短い名前の表にない。
    let old = "backspaces_with_bs OTbs crt_no_scrolling OTns no_correctly_working_cr OTnc gnu_has_meta_key OTMT linefeed_is_newline OTNL has_hardware_tabs OTpt \
        return_does_clr_eol OTxr magic_cookie_glitch_ul OTug carriage_return_delay OTdC new_line_delay OTdN backspace_delay OTdB horizontal_tab_delay OTdT \
        number_of_function_keys OTkn termcap_init2 OTi2 termcap_reset OTrs linefeed_if_not_lf OTnl backspace_if_not_bs OTbc other_non_function_keys OTko \
        arrow_key_map OTma acs_ulcorner OTG2 acs_llcorner OTG3 acs_urcorner OTG1 acs_lrcorner OTG4 acs_ltee OTGR acs_rtee OTGL acs_btee OTGU acs_ttee OTGD \
        acs_hline OTGH acs_vline OTGV acs_plus OTGC memory_lock meml memory_unlock memu box_chars_1 box1";
    let mut short: HashMap<String, String> = old.split_whitespace().map(String::from).collect::<Vec<_>>().chunks(2).map(|p| (p[0].clone(), p[1].clone())).collect();
    short.extend(words("TERMINFO").chunks(2).map(|p| (p[0].clone(), p[1].clone())));
    let mut f = File::new("terminfo", "terminfo");
    for (name, from) in [("FLAGS", "BOOLEAN"), ("NUMBERS", "NUMBER"), ("STRINGS", "STRING")] {
        let names: Vec<String> = words(from).iter().map(|w| short.get(w).cloned().unwrap_or_else(|| w.replace("key_f", "kf"))).collect();
        write!(f.0, "\npriv const {name}: [str; {}] = [\n", names.len()).unwrap();
        for row in names.chunks(16) { writeln!(f.0, "    {}", row.iter().map(|n| format!("\"{n}\",")).collect::<Vec<_>>().join(" ")).unwrap() }
        f.0 += "]\n";
    }
    f.save("terminfo");
}

fn main() {
    let all: Vec<(&str, fn())> = vec![
        ("html_parser", html), ("ucd", ucd), ("stringprep", stringprep), ("encoding", encodings), ("crc", crc), ("bidi", bidi), ("linebreak", linebreak),
        ("segmentation", segmentation), ("normalization", normalization), ("caseless", caseless), ("security", security), ("deunicode", deunicode),
        ("num_format", num_format), ("terminfo", terminfo), ("spdx", spdx),
    ];
    let only: Vec<String> = std::env::args().skip(1).collect();
    let picked = all.iter().filter(|(name, _)| only.is_empty() || only.iter().any(|o| o == name));
    std::thread::scope(|s| picked.for_each(|(_, make)| { s.spawn(make); }));
}
