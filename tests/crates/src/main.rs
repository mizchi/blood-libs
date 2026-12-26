//! tests/crates/oracle.blood と同じ入力を本物の crate で処理し、同じ書式で書き出す。
mod crypto;
mod css;
mod data;
mod formats;
mod html;
mod math;
mod media;
mod select;
mod strings;
mod structures;
mod text;
mod web;

use heck::*;
use itertools::{EitherOrBoth, Itertools, MinMaxResult};
use serde::Deserialize;
use std::fmt::Write as _;
use std::io::{Read, Write as _};
use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

#[derive(Deserialize)]
struct Case {
    op: String,
    #[serde(default)]
    a: String,
    #[serde(default)]
    b: String,
    #[serde(default)]
    xs: Vec<u64>,
    #[serde(default)]
    ys: Vec<u64>,
    #[serde(default)]
    n: usize,
    #[serde(default)]
    p: Vec<u8>,
    #[serde(default)]
    q: Vec<u8>,
    #[serde(default)]
    r: Vec<u8>,
    #[serde(default)]
    s: Vec<u8>,
    #[serde(default)]
    fs: Vec<f64>,
    #[serde(default)]
    ss: Vec<String>,
}

/// 本物が異常終了する入力でも、続きを比べる。
fn quiet<T>(f: impl FnOnce() -> T + std::panic::UnwindSafe) -> Option<T> {
    let hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    let got = std::panic::catch_unwind(f);
    std::panic::set_hook(hook);
    got.ok()
}

fn bzip(data: &[u8], level: usize) -> Vec<u8> {
    let mut w = bzip2::write::BzEncoder::new(Vec::new(), bzip2::Compression::new(level as u32));
    w.write_all(data).unwrap();
    w.finish().unwrap()
}

// 大きな入力は送らずに、両側で同じ列を作る。
fn noise(seed: u64, kinds: u64, len: usize) -> Vec<u8> {
    let mut out = Vec::new();
    let mut x = seed;
    while out.len() < len {
        x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let run = if x >> 52 == 0 { x >> 40 & 1023 } else { 1 };
        for _ in 0..run { out.push((x >> 33) as u8 % kinds as u8) }
    }
    out.truncate(len);
    out
}

fn row(it: impl IntoIterator<Item = u64>) -> String {
    rows([it].into_iter())
}

fn rows<R: IntoIterator<Item = u64>>(it: impl Iterator<Item = R>) -> String {
    it.map(|r| format!("[{}]", r.into_iter().join(","))).collect()
}

fn text<T: serde::Serialize + ?Sized>(s: &T) -> String {
    serde_json::to_string(s).unwrap()
}

fn bits(x: f64) -> String {
    format!("{:016x}", x.to_bits())
}

fn put_bytes(data: Option<Vec<u8>>) -> String {
    data.map_or("error".into(), |d| rows([d.into_iter().map(u64::from)].into_iter()))
}

/// crc は方式を型と定数で選ぶので、名前から引ける表をここで作る。
fn crc_of(name: &str, data: &[u8]) -> String {
    macro_rules! table {
        ($($width:ty: $($id:ident)*;)*) => {
            match name.replace(['-', '/'], "_").as_str() { $($(stringify!($id) => crc::Crc::<$width>::new(&crc_catalog::$id).checksum(data).to_string(),)*)* _ => panic!("{name}") }
        };
    }
    table! {
        u8:
            CRC_3_GSM CRC_3_ROHC CRC_4_G_704 CRC_4_INTERLAKEN CRC_5_EPC_C1G2 CRC_5_G_704 CRC_5_USB
            CRC_6_CDMA2000_A CRC_6_CDMA2000_B CRC_6_DARC CRC_6_G_704 CRC_6_GSM CRC_7_MMC CRC_7_ROHC CRC_7_UMTS
            CRC_8_AUTOSAR CRC_8_BLUETOOTH CRC_8_CDMA2000 CRC_8_DARC CRC_8_DVB_S2 CRC_8_GSM_A CRC_8_GSM_B
            CRC_8_HITAG CRC_8_I_432_1 CRC_8_I_CODE CRC_8_LTE CRC_8_MAXIM_DOW CRC_8_MIFARE_MAD CRC_8_NRSC_5
            CRC_8_OPENSAFETY CRC_8_ROHC CRC_8_SAE_J1850 CRC_8_SMBUS CRC_8_TECH_3250 CRC_8_WCDMA;
        u16:
            CRC_10_ATM CRC_10_CDMA2000 CRC_10_GSM CRC_11_FLEXRAY CRC_11_UMTS CRC_12_CDMA2000 CRC_12_DECT
            CRC_12_GSM CRC_12_UMTS CRC_13_BBC CRC_14_DARC CRC_14_GSM CRC_15_CAN CRC_15_MPT1327 CRC_16_ARC
            CRC_16_CDMA2000 CRC_16_CMS CRC_16_DDS_110 CRC_16_DECT_R CRC_16_DECT_X CRC_16_DNP CRC_16_EN_13757
            CRC_16_GENIBUS CRC_16_GSM CRC_16_IBM_3740 CRC_16_IBM_SDLC CRC_16_ISO_IEC_14443_3_A CRC_16_KERMIT
            CRC_16_LJ1200 CRC_16_M17 CRC_16_MAXIM_DOW CRC_16_MCRF4XX CRC_16_MODBUS CRC_16_NRSC_5
            CRC_16_OPENSAFETY_A CRC_16_OPENSAFETY_B CRC_16_PROFIBUS CRC_16_RIELLO CRC_16_SPI_FUJITSU
            CRC_16_T10_DIF CRC_16_TELEDISK CRC_16_TMS37157 CRC_16_UMTS CRC_16_USB CRC_16_XMODEM;
        u32:
            CRC_17_CAN_FD CRC_21_CAN_FD CRC_24_BLE CRC_24_FLEXRAY_A CRC_24_FLEXRAY_B CRC_24_INTERLAKEN
            CRC_24_LTE_A CRC_24_LTE_B CRC_24_OPENPGP CRC_24_OS_9 CRC_30_CDMA CRC_31_PHILIPS CRC_32_AIXM
            CRC_32_AUTOSAR CRC_32_BASE91_D CRC_32_BZIP2 CRC_32_CD_ROM_EDC CRC_32_CKSUM CRC_32_ISCSI
            CRC_32_ISO_HDLC CRC_32_JAMCRC CRC_32_MEF CRC_32_MPEG_2 CRC_32_XFER;
        u64:
            CRC_40_GSM CRC_64_ECMA_182 CRC_64_GO_ISO CRC_64_MS CRC_64_NVME CRC_64_REDIS CRC_64_WE CRC_64_XZ;
    }
}

/// xs を 3 つずつ、操作の番号、位置、値として読み、操作のたびに中身を書き出す。
fn vectors(c: &Case) -> String {
    let mut out = String::new();
    let mut small: smallvec::SmallVec<[u64; 4]> = smallvec::SmallVec::from_slice(&c.ys);
    let mut fixed: arrayvec::ArrayVec<u64, 4> = arrayvec::ArrayVec::new();
    // Rust 版は空になってもヒープに留まり、こちらは配列へ戻る。空になるまでの間だけ比べる。
    let mut emptied = false;
    for op in c.xs.chunks_exact(3) {
        let (n, m, x) = (small.len(), fixed.len(), op[2]);
        let (i, j) = (op[1] as usize, op[1] as usize);
        match op[0] {
            0 => {
                small.push(x);
                if fixed.try_push(x).is_err() { out += "full" }
            }
            1 => out += &row([small.pop().unwrap_or(99), fixed.pop().unwrap_or(99)]),
            2 => {
                small.insert(i % (n + 1), x);
                if fixed.try_insert(j % (m + 1), x).is_err() { out += "full" }
            }
            3 => {
                if n > 0 { out += &row([small.remove(i % n)]) }
                if m > 0 { out += &row([fixed.remove(j % m)]) }
            }
            4 => {
                small.truncate(i);
                fixed.truncate(j);
            }
            5 => small.extend_from_slice(&c.ys),
            _ => {
                small.sort();
                fixed.sort();
            }
        }
        emptied |= small.is_empty();
        out += &rows([small.to_vec(), fixed.to_vec()].into_iter());
        out += &row([small.len() as u64, fixed.len() as u64, fixed.capacity() as u64, fixed.is_full() as u64, (!emptied && small.spilled()) as u64]);
    }
    out
}

type Text<'a> = winnow::stream::LocatingSlice<&'a str>;
type Modal<T> = winnow::ModalResult<T>;

fn expression(i: &mut Text) -> Modal<String> {
    use winnow::{ascii::multispace0, combinator::preceded, prelude::*, token::one_of};
    let first = operand(i)?;
    winnow::combinator::repeat(0.., (preceded(multispace0, one_of(['+', '-'])), operand))
        .fold(move || first.clone(), |a, (op, b): (char, String)| format!("({op} {a} {b})"))
        .parse_next(i)
}
fn operand(i: &mut Text) -> Modal<String> {
    use winnow::ascii::{dec_uint, digit1, multispace0};
    use winnow::combinator::{alt, cut_err, delimited, opt, peek, preceded, separated};
    use winnow::{prelude::*, token::{one_of, take_until, take_while}};
    use winnow::error::StrContext::Label;
    let digits = (dec_uint::<_, u64, _>, opt(preceded('.', digit1)), peek(opt(one_of(']')))).take().map(str::to_string);
    let group = delimited('(', cut_err(expression), (multispace0, cut_err(')').context(Label("close"))));
    let call = (take_while(1.., char::is_alphabetic), delimited('[', separated(1.., expression, ','), ']'))
        .map(|(name, args): (&str, Vec<String>)| format!("({name} {})", args.join(" ")));
    let quoted = delimited('\'', take_until(0.., "'"), '\'').map(|s: &str| format!("<{s}>"));
    preceded(multispace0, alt((digits, group, call, quoted))).parse_next(i)
}

fn wrapping(c: &Case) -> textwrap::Options<'static> {
    use textwrap::*;
    let indents = ["", "* ", "あ", "    "];
    let penalties = if c.xs[6] == 0 {
        wrap_algorithms::Penalties::new()
    } else {
        wrap_algorithms::Penalties {
            nline_penalty: c.xs[6] as usize,
            overflow_penalty: c.xs[7] as usize,
            short_last_line_fraction: c.xs[8] as usize,
            short_last_line_penalty: c.xs[9] as usize,
            hyphen_penalty: 25,
        }
    };
    Options::new(c.n as usize)
        .initial_indent(indents[c.xs[0] as usize])
        .subsequent_indent(indents[c.xs[1] as usize])
        .break_words(c.xs[2] == 1)
        .wrap_algorithm(if c.xs[3] == 1 { WrapAlgorithm::OptimalFit(penalties) } else { WrapAlgorithm::FirstFit })
        .word_separator(if c.xs[4] == 1 { WordSeparator::UnicodeBreakProperties } else { WordSeparator::AsciiSpace })
        .word_splitter(if c.xs[5] & 1 == 1 { WordSplitter::HyphenSplitter } else { WordSplitter::NoHyphenation })
        .preserve_trailing_space(c.xs[5] & 2 == 2)
        .line_ending(if c.xs[5] & 4 == 4 { LineEnding::CRLF } else { LineEnding::LF })
}

fn run(c: &Case) -> String {
    let xs = || c.xs.iter().copied();
    let ys = || c.ys.iter().copied();
    let bytes: Vec<u8> = if c.op.starts_with("half") { vec![] } else { c.xs.iter().map(|&x| x as u8).collect() };
    let lists = || c.xs.chunks(c.n).map(|r| r.to_vec());
    match c.op.as_str() {
        "itertools.combinations" => rows(xs().combinations(c.n)),
        "itertools.multisets" => rows(xs().combinations_with_replacement(c.n)),
        "itertools.permutations" => rows(xs().permutations(c.n)),
        "itertools.powerset" => rows(xs().powerset()),
        "itertools.product" => rows(lists().multi_cartesian_product()),
        "itertools.windows" => rows(c.xs.windows(c.n).map(|w| w.to_vec())),
        "itertools.chunk_by" => rows(c.xs.chunk_by(|a, b| a % 3 == b % 3).map(|w| w.to_vec())),
        "itertools.interleave" => rows([xs().interleave(ys())].into_iter()),
        "itertools.unique" => rows([xs().unique()].into_iter()),
        "itertools.unique_by" => rows([xs().unique_by(|x| x % 5)].into_iter()),
        "itertools.duplicates" => rows([xs().duplicates()].into_iter()),
        "itertools.intersperse" => rows([Itertools::intersperse(xs(), 99)].into_iter()),
        "itertools.kmerge" => rows([lists().map(|r| r.into_iter().sorted()).kmerge()].into_iter()),
        "itertools.run_lengths" => rows(xs().dedup_with_count().map(|(n, x)| [n as u64, x])),
        "itertools.counts" => rows(xs().counts().into_iter().sorted().map(|(x, n)| [x, n as u64])),
        "itertools.partition" => {
            let (yes, no): (Vec<u64>, Vec<u64>) = xs().partition(|x| x % 3 == 0);
            rows([yes, no].into_iter())
        }
        "itertools.minmax" => match c.xs.iter().enumerate().minmax_by_key(|p| *p.1) {
            MinMaxResult::NoElements => String::new(),
            MinMaxResult::OneElement(a) => format!("[{},{}]", a.0, a.0),
            MinMaxResult::MinMax(a, b) => format!("[{},{}]", a.0, b.0),
        },
        "itertools.all_equal" => xs().all_equal().to_string(),
        "itertools.zip_longest" => rows(xs().zip_longest(ys()).map(|p| match p {
            EitherOrBoth::Both(a, b) => vec![0, a, b],
            EitherOrBoth::Left(a) => vec![1, a],
            EitherOrBoth::Right(b) => vec![2, b],
        })),
        "shlex.split" => text(&shlex::split(&c.a)),
        "shlex.quote" => match shlex::try_quote(&c.a) {
            Ok(q) => text(&q),
            Err(_) => text("error"),
        },
        "shlex.join" => match shlex::try_join([c.a.as_str(), "", c.b.as_str()]) {
            Ok(q) => text(&q),
            Err(_) => text("error"),
        },
        "smallvec" => vectors(&c),
        "heck" => {
            let s = c.a.as_str();
            text(&[
                s.to_snake_case(),
                s.to_shouty_snake_case(),
                s.to_kebab_case(),
                s.to_shouty_kebab_case(),
                s.to_lower_camel_case(),
                s.to_upper_camel_case(),
                s.to_title_case(),
                s.to_train_case(),
            ])
        }
        "strsim" => {
            let (a, b) = (c.a.as_str(), c.b.as_str());
            let mut out = strsim::hamming(a, b).map_or("-".into(), |d| d.to_string());
            for d in [strsim::levenshtein(a, b), strsim::osa_distance(a, b), strsim::damerau_levenshtein(a, b)] {
                write!(out, " {d}").unwrap();
            }
            for x in [
                strsim::jaro(a, b),
                strsim::jaro_winkler(a, b),
                strsim::normalized_levenshtein(a, b),
                strsim::normalized_damerau_levenshtein(a, b),
            ] {
                write!(out, " {}", bits(x)).unwrap();
            }
            out
        }
        "normalization" => {
            let s = c.a.as_str();
            let all: [String; 4] = [s.nfc().collect(), s.nfd().collect(), s.nfkc().collect(), s.nfkd().collect()];
            let classes = s.chars().map(|c| format!(" {}", unicode_normalization::char::canonical_combining_class(c)));
            text(&all) + &classes.collect::<String>()
        }
        "segmentation" => {
            fn sizes<'a>(it: impl Iterator<Item = &'a str>) -> Vec<u64> {
                it.map(|p| p.len() as u64).collect()
            }
            let s = c.a.as_str();
            rows([
                sizes(s.split_word_bounds()),
                sizes(s.unicode_words()),
                sizes(s.split_sentence_bounds()),
                sizes(s.unicode_sentences()),
            ].into_iter())
        }
        "humantime.parse" => {
            use humantime::DurationError as E;
            match humantime::parse_duration(&c.a) {
                Ok(d) if d.as_nanos() <= i64::MAX as u128 => d.as_nanos().to_string(),
                Ok(_) | Err(E::NumberOverflow) => "overflow".into(),
                Err(E::Empty) => "empty".into(),
                // Rust 版は手前の空白の位置を返す。
                Err(E::NumberExpected(at)) => format!("number {}", c.a.len() - c.a[at..].trim_start().len()),
                Err(E::InvalidCharacter(at)) => format!("invalid {at}"),
                Err(E::UnknownUnit { start, end, .. }) => format!("unit {start} {end}"),
            }
        }
        "humantime.format" => humantime::format_duration(std::time::Duration::from_nanos(c.n as u64)).to_string(),
        "crc" => crc_of(&c.a, &bytes),
        "encoding.decode" => {
            let encoding = encoding_rs::Encoding::for_label(c.a.as_bytes()).unwrap();
            let (all, bad) = encoding.decode_without_bom_handling(&bytes);
            format!("{} {bad} {}{}", encoding.name(), text(&all), text(&encoding.decode(&bytes).0))
        }
        "encoding.encode" => {
            let (got, _, bad) = encoding_rs::Encoding::for_label(c.a.as_bytes()).unwrap().encode(&c.b);
            format!("{bad} {}", put_bytes(Some(got.into_owned())))
        }
        "bs58" => {
            use bs58::Alphabet;
            let plain = [Alphabet::BITCOIN, Alphabet::RIPPLE, Alphabet::FLICKR].map(|a| bs58::encode(&bytes).with_alphabet(a).into_string());
            format!("{} {}", plain.join(" "), bs58::encode(&bytes).with_check().into_string())
        }
        "bs58.decode" => put_bytes(bs58::decode(&c.a).into_vec().ok()),
        "bs58.decode_check" => put_bytes(bs58::decode(&c.a).with_check(None).into_vec().ok()),
        "cobs" => put_bytes(Some(cobs::encode_vec(&bytes))),
        "cobs.decode" => put_bytes(if bytes.contains(&0) { None } else { cobs::decode_vec(&bytes).ok() }),
        "bzip2" => put_bytes(Some(bzip(&bytes, c.n))),
        "bzip2.decode" => {
            let mut out = Vec::new();
            put_bytes(bzip2::read::MultiBzDecoder::new(&bytes[..]).read_to_end(&mut out).ok().map(|_| out))
        }
        "bzip2.big" => {
            let packed = bzip(&noise(c.xs[0], c.xs[1], c.xs[2] as usize), c.n);
            row([packed.len() as u64, u64::from(crc::Crc::<u32>::new(&crc::CRC_32_BZIP2).checksum(&packed)), 1])
        }
        "lzw" | "lzw.decode" => {
            use weezl::{decode, encode, BitOrder};
            let (order, size) = (if c.n & 1 == 0 { BitOrder::Msb } else { BitOrder::Lsb }, (c.n / 4) as u8);
            put_bytes(match (c.op.as_str(), c.n & 2 != 0) {
                ("lzw", false) => encode::Encoder::new(order, size).encode(&bytes).ok(),
                ("lzw", true) => encode::Encoder::with_tiff_size_switch(order, size).encode(&bytes).ok(),
                (_, false) => decode::Decoder::new(order, size).decode(&bytes).ok(),
                (_, true) => decode::Decoder::with_tiff_size_switch(order, size).decode(&bytes).ok(),
            })
        }
        "email" => {
            use email_address::{EmailAddress, Error::*};
            match c.b.parse::<EmailAddress>() {
                Ok(a) => {
                    let parts = [a.display_part(), a.local_part(), &a.domain().to_ascii_lowercase()].map(text).concat();
                    // Rust 版の to_uri は RFC 3986 で使えない文字の一部を残すので、差の出ない宛先だけ比べる。
                    let plain = |b: u8| b.is_ascii_alphanumeric() || b"-._@+=&?/#$%,[]:".contains(&b);
                    let short: Result<EmailAddress, _> = format!("{}@{}", a.local_part(), a.domain().to_ascii_lowercase()).parse();
                    match short { Ok(a) if a.as_str().bytes().all(plain) => parts + &text(&a.to_uri()), _ => parts }
                }
                Err(MissingSeparator) => "Error.NoAt".into(),
                Err(LocalPartEmpty | DomainEmpty | SubDomainEmpty) => "Error.Empty".into(),
                Err(LocalPartTooLong | DomainTooLong | SubDomainTooLong) => "Error.TooLong".into(),
                Err(InvalidCharacter | MissingDisplayName) => "Error.Character".into(),
                Err(MissingEndBracket) => "Error.NoBrackets".into(),
                Err(e) => format!("{e:?}"),
            }
        }
        "unit_prefix" => {
            use unit_prefix::NumberPrefix::{self, *};
            let x = f64::from_bits(c.xs[0]);
            [NumberPrefix::decimal(x), NumberPrefix::binary(x)].map(|p| match p {
                Standalone(x) => format!("[{}] ", x.to_bits()),
                Prefixed(p, x) => format!("[{}]{} {}", x.to_bits(), p.symbol(), p.lower()),
            }).concat()
        }
        "complex" | "complex.near" => {
            use num_complex::Complex;
            let f: Vec<f64> = c.xs.iter().map(|&x| f64::from_bits(x)).collect();
            let (z, w) = (Complex::new(f[0], f[1]), Complex::new(f[2], f[3]));
            let y = if z.is_finite() { z } else { Complex::ONE };
            let all = if c.op == "complex" {
                vec![z + w, z - w, z * w, z / w, -z, z.conj(), z.inv(), z.scale(w.re), z.unscale(w.re)]
            } else {
                vec![
                    z.fdiv(w), z.exp(), z.ln(), z.sqrt(), z.cbrt(), z.powi(c.xs[4] as i32 - 8), z.powf(w.re), z.powc(w),
                    z.sin(), z.cos(), z.tan(), z.sinh(), z.cosh(), z.tanh(), z.asin(), z.acos(), z.atan(), z.asinh(), y.acosh(), y.atanh(),
                    Complex::from_polar(w.re, w.im), Complex::cis(w.im), Complex::new(z.norm(), z.arg()),
                ]
            };
            row(all.iter().flat_map(|r| [r.re.to_bits(), r.im.to_bits()]))
        }
        "complex.parse" => c.a.parse::<num_complex::Complex<f64>>().map_or("error".into(), |z| row([(z.re + 0.0).to_bits(), (z.im + 0.0).to_bits()])),
        "bidi" => {
            let base = c.n.checked_sub(1).map(|n| unicode_bidi::Level::new(n as u8).unwrap());
            let b = unicode_bidi::BidiInfo::new(&c.b, base);
            let mut out = row(b.levels.iter().map(|l| l.number() as u64));
            for p in &b.paragraphs {
                let (start, end) = (p.range.start, p.range.end);
                let mut middle = start + (end - start) / 2;
                while !c.b.is_char_boundary(middle) {
                    middle -= 1;
                }
                for from in [start, middle] {
                    out += &row([from as u64, end as u64, p.level.number() as u64]);
                    if from < end {
                        let (levels, runs) = b.visual_runs(p, from..end);
                        for r in runs {
                            out += &row([r.start as u64, r.end as u64, levels[r.start].number() as u64]);
                        }
                    }
                    if b.levels[from..end].iter().any(|l| l.is_rtl()) {
                        out += &text(&b.reorder_line(p, from..end));
                    }
                }
            }
            out
        }
        "linebreak" => {
            // 既定の構築子は Unicode 15.1 の規則なので、17 の規則の方を使う。
            thread_local! {
                static LINES: icu_segmenter::LineSegmenter = icu_segmenter::LineSegmenter::try_new_17_for_non_complex_script_unstable(
                    &icu_segmenter::provider::Baked, Default::default(),
                ).unwrap();
            }
            LINES.with(|lines| {
                let mut found = lines.as_borrowed().segment_str(&c.b);
                let mut out = String::new();
                while let Some(at) = found.next() {
                    if at > 0 {
                        // is_mandatory は、この規則の表ではいつも false を返す。
                        let hard = c.b[..at].ends_with(['\n', '\r', '\x0b', '\x0c', '\u{85}', '\u{2028}', '\u{2029}']);
                        out += &row([at as u64, u64::from(hard || at == c.b.len())]);
                    }
                }
                out
            })
        }
        "smawk" => {
            let square = |a: u64, b: u64| a.abs_diff(b) * a.abs_diff(b);
            let matrix: Vec<Vec<u64>> = c.xs.iter().map(|&x| c.ys.iter().map(|&y| square(x, y)).collect()).collect();
            let index = |xs: Vec<usize>| row(xs.into_iter().map(|x| x as u64));
            let found = smawk::online_column_minima(c.n as u64, c.xs.len(), |known, i, j| known[i].1 + square(c.xs[j], c.xs[i] + c.n as u64));
            index(smawk::column_minima(&matrix)) + &index(smawk::row_minima(&matrix)) + &rows(found.iter().map(|&(row, value)| [row as u64, value]))
        }
        "textwrap" => textwrap::wrap(&c.b, wrapping(c)).iter().map(|line| text(line)).collect(),
        "textwrap.lines" => {
            let (plain, found) = textwrap::unfill(&c.b);
            [
                text(&textwrap::indent(&c.b, &c.a)),
                text(&textwrap::dedent(&c.b)),
                text(&plain),
                found.width.to_string(),
                text(found.initial_indent),
                text(found.subsequent_indent),
                text(found.line_ending.as_str()),
                text(&textwrap::refill(&c.b, wrapping(c))),
            ]
            .concat()
        }
        "textwrap.columns" => textwrap::wrap_columns(&c.b, c.ys[0] as usize, wrapping(c), "| ", " | ", " |").iter().map(|line| text(line)).collect(),
        "half.widen" => rows(c.xs.iter().map(|&x| {
            let (f, b) = (half::f16::from_bits(x as u16), half::bf16::from_bits(x as u16));
            [f.to_f32().to_bits() as u64, f.to_f64().to_bits(), b.to_f32().to_bits() as u64, b.to_f64().to_bits()]
        })),
        "half.narrow" => rows(c.xs.iter().map(|&x| {
            let (d, s) = (f64::from_bits(x), f32::from_bits((x >> 32) as u32));
            [half::f16::from_f32(s).to_bits(), half::f16::from_f64(d).to_bits(), half::bf16::from_f32(s).to_bits(), half::bf16::from_f64(d).to_bits()].map(u64::from)
        })),
        "winnow" => {
            use winnow::Parser;
            // cut の印は Parser::parse が剥がすので、parse_next と eof で代える。
            let mut input = winnow::stream::LocatingSlice::new(c.a.as_str());
            match (expression, winnow::combinator::eof).parse_next(&mut input) {
                Ok((tree, _)) => tree,
                Err(winnow::error::ErrMode::Cut(e)) if e.context().next().is_some() => {
                    let before = &c.a[..winnow::stream::Location::current_token_start(&input)];
                    let line = before.split('\n').next_back().unwrap();
                    format!("line {}, column {}: expected `)`", before.matches('\n').count() + 1, line.chars().count() + 1)
                }
                Err(winnow::error::ErrMode::Cut(_)) => "cut".into(),
                Err(_) => "error".into(),
            }
        }
        "strsim.dice" => bits(strsim::sorensen_dice(&c.a, &c.b)),
        other => {
            let groups: &[fn(&Case) -> Option<String>] = &[text::run, math::run, crypto::run, formats::run, strings::run, data::run, media::run, web::run, structures::run];
            groups.iter().find_map(|run| run(c)).unwrap_or_else(|| panic!("unknown op {other}"))
        }
    }
}

fn main() {
    let path = std::env::args().nth(1).expect("cases file");
    let mut out = String::new();
    for line in std::fs::read_to_string(path).unwrap().lines() {
        out.push_str(&run(&serde_json::from_str(line).unwrap()));
        out.push('\n');
    }
    print!("{out}");
}
