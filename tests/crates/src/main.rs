//! crates/oracle.blood と同じ入力を本物の crate で処理し、同じ書式で書き出す。
use heck::*;
use itertools::{EitherOrBoth, Itertools, MinMaxResult};
use serde::Deserialize;
use std::fmt::Write as _;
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

fn run(c: &Case) -> String {
    let xs = || c.xs.iter().copied();
    let ys = || c.ys.iter().copied();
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
        "itertools.counts" => rows(xs().dedup_with_count().map(|(n, x)| [n as u64, x])),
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
        "strsim.dice" => bits(strsim::sorensen_dice(&c.a, &c.b)),
        other => panic!("unknown op {other}"),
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
