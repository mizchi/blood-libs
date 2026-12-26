//! 本物の crate と pkgs/ の移植に同じ入力を与え、出力が同じことを確かめながら、交互に時間を測る。
//! 照合と計測の順番は roracle に任せる。移植は bench/*.blood の静的ライブラリをつなぐ。bench/crates.py が使う。
mod basic;
mod crypto;
mod data;
mod formats;
mod indexes;
mod input;
mod media;
mod strings;
mod structures;
mod structs;
mod web;

pub use input::*;
use roracle::{BenchConfig, Observation, OracleGroup, Status};
use std::cell::Cell;
use std::ffi::{c_char, CStr};
use std::hint::black_box;
use std::rc::Rc;
use std::time::Instant;

// 移植のライブラリのハッシュ。変わったときに cargo がつなぎ直すように、ここで読む。
const _: Option<&str> = option_env!("PORTS");

#[link(name = "ports", kind = "static")]
extern "C" {
    fn ports_bench(
        op: *const u8, op_len: usize, s: *const u8, s_len: usize, ss: *const u8, ss_len: usize, b: *const u8, b_len: usize,
        xs: *const u64, xs_len: usize, fs: *const f64, fs_len: usize, n: u64, passes: u64,
        out: *mut u8, out_len: usize, done: *mut u64, done_len: usize,
    ) -> bool;
    fn blood_last_trap_msg() -> *const c_char;
}

pub struct Clock {
    passes: u64,
    ns: u64,
}

impl Clock {
    /// `work` を何周もして時間を測り、結果を 1 つ返す。入力の準備と結果の書き出しは、この外に置く。
    /// 前の周の結果を捨てる時間は含む。Blood の `time` と同じ形にする。
    pub fn time<'a, P, T>(&mut self, held: &'a P, work: impl Fn(&'a P) -> T) -> T {
        let mut kept = [work(black_box(held)), work(black_box(held))];
        let start = Instant::now();
        for i in 0..self.passes {
            // 書き込む先を隠し、使われない周の計算を消させない。
            kept[black_box(i & 1) as usize] = work(black_box(held));
        }
        self.ns = start.elapsed().as_nanos() as u64;
        let [_, last] = kept;
        last
    }
}

/// 比べる結果を並べる。書き方は bench.blood の Out とそろえる。
#[derive(Default)]
pub struct Out(Vec<u8>);

impl Out {
    pub fn bytes(&mut self, data: &[u8]) { self.0.extend_from_slice(data) }
    pub fn text(&mut self, s: &str) {
        self.bytes(s.as_bytes());
        self.0.push(b'\n');
    }
    pub fn texts<S: AsRef<str>>(&mut self, all: impl IntoIterator<Item = S>) { all.into_iter().for_each(|s| self.text(s.as_ref())) }
    pub fn num(&mut self, x: u64) { self.text(&x.to_string()) }
    pub fn nums(&mut self, all: impl IntoIterator<Item = u64>) { all.into_iter().for_each(|x| self.num(x)) }
    pub fn float(&mut self, x: f64) { self.num(x.to_bits()) }
    /// 数学ライブラリごとに違う最後の数桁を落とす。
    pub fn near(&mut self, x: f64) { self.num(((x + 0.0) as f32).to_bits().into()) }
}

type Run = fn(&Input, &mut Clock, &mut Out);

pub struct Bench {
    /// "パッケージ.場面"。移植の側はこの名前で処理を選ぶ。
    name: &'static str,
    /// Cargo.toml での crate の名前。
    original: &'static str,
    what: &'static str,
    input: Input,
    run: Run,
}

pub fn bench(name: &'static str, original: &'static str, what: &'static str, input: Input, run: Run) -> Bench {
    Bench { name, original, what, input, run }
}

/// 乱数の入力で、出力の全体を比べる。`make` は、だんだん大きくなる 0 からの大きさを受け取る。
pub struct Check {
    /// "パッケージ.check" の形。計測の場面と同じように、移植の側はこの名前で処理を選ぶ。
    name: &'static str,
    make: fn(&mut Dice, usize) -> Input,
    run: fn(&Input, &mut Out),
}

pub fn check(name: &'static str, make: fn(&mut Dice, usize) -> Input, run: fn(&Input, &mut Out)) -> Check { Check { name, make, run } }

type Outcome = Result<(Vec<u8>, u64), String>;

fn original(bench: &Bench, passes: u64) -> Outcome {
    let (mut clock, mut out) = (Clock { passes, ns: 0 }, Out::default());
    (bench.run)(&bench.input, &mut clock, &mut out);
    Ok((out.0, clock.ns))
}

fn port(name: &str, i: &Input, passes: u64) -> Outcome {
    let ss: String = i.ss.iter().flat_map(|s| [s.as_str(), "\0"]).collect();
    let (mut out, mut done) = (vec![0u8; 1 << 24], [0u64; 2]);
    let ok = unsafe {
        ports_bench(
            name.as_ptr(), name.len(), i.s.as_ptr(), i.s.len(), ss.as_ptr(), ss.len(), i.b.as_ptr(), i.b.len(),
            i.xs.as_ptr(), i.xs.len(), i.fs.as_ptr(), i.fs.len(), i.n, passes,
            out.as_mut_ptr(), out.len(), done.as_mut_ptr(), done.len(),
        )
    };
    if !ok {
        let trap = unsafe { blood_last_trap_msg() };
        let why = if trap.is_null() { "failed".into() } else { unsafe { CStr::from_ptr(trap) }.to_string_lossy() };
        return Err(format!("blood: {why}"));
    }
    out.truncate(done[0] as usize);
    Ok((out, done[1]))
}

/// 1 回の計測がおよそ `sample` ns になる周回数を最初の 1 周から決め、1 周あたりの時間だけ `now` を進める。
fn timed<'a>(now: &'a Cell<u64>, sample: u64, run: impl Fn(u64) -> Outcome + 'a) -> impl FnMut(&()) -> Observation<Rc<Vec<u8>>> + 'a {
    let mut passes = 0;
    move |_| match run(passes.max(1)) {
        Ok((out, ns)) => {
            now.set(now.get() + (ns / passes.max(1)).max(1));
            if passes == 0 {
                passes = (sample / ns.max(1)).clamp(1, 1 << 20);
            }
            Observation::value(Rc::new(out))
        }
        Err(message) => Observation::Error { message },
    }
}

fn measure(bench: &Bench, samples: u32) -> serde_json::Value {
    let now = Cell::new(0);
    let sample = 2_000_000;
    let mut group = OracleGroup::new(bench.name);
    group
        .case("input", ())
        .reference("original", |_| Observation::value(Rc::new(original(bench, 1).unwrap().0)))
        .test_function("rust", timed(&now, sample, |passes| original(bench, passes)))
        .test_function("blood", timed(&now, sample, |passes| port(bench.name, &bench.input, passes)));
    let config = BenchConfig { baseline: "rust".into(), scope: "one pass over the input".into(), samples, warmup: 1, ..Default::default() };
    let report = group.bench_with_clock(config, || now.get()).unwrap();
    if report.status != Status::Matched {
        let got = &report.preflight.cases[0];
        let show = |o: &Observation<Rc<Vec<u8>>>| match o {
            Observation::Value { value } => String::from_utf8_lossy(value).into_owned(),
            Observation::Error { message } => message.clone(),
            _ => String::new(),
        };
        let (want, got) = (show(&got.reference), show(&got.comparisons[1].actual));
        // 最初に食い違った文字の少し手前から見せる。
        let same = want.chars().zip(got.chars()).take_while(|(a, b)| a == b).count();
        let near = |s: &str| s.chars().skip(same.saturating_sub(40)).take(120).collect::<String>();
        return serde_json::json!({"name": bench.name, "status": report.status, "same": same, "rust": near(&want), "blood": near(&got)});
    }
    let of = |i: usize| &report.cases[0].measurements[i];
    serde_json::json!({
        "name": bench.name, "crate": bench.original, "what": bench.what, "status": report.status,
        "bytes": report.preflight.cases[0].reference_len(), "rust": of(0), "blood": of(1), "speedup": of(1).speedup,
    })
}

/// 入力の並びから、`at` 番目のかたまりを抜いたものを順に作る。食い違いの残る小さい入力を探すのに使う。
fn smaller(i: &Input) -> Vec<Input> {
    fn cut<T: Clone>(all: &[T]) -> Vec<Vec<T>> {
        let mut out = Vec::new();
        let mut size = all.len().div_ceil(2);
        while size > 0 && out.len() < 400 {
            out.extend((0..all.len()).step_by(size).map(|at| [&all[..at], &all[(at + size).min(all.len())..]].concat()));
            size = if size == 1 { 0 } else { size.div_ceil(2) };
        }
        out
    }
    let xs = cut(&i.xs).into_iter().map(|xs| Input { xs, ..i.clone() });
    let fs = cut(&i.fs).into_iter().map(|fs| Input { fs, ..i.clone() });
    let ss = cut(&i.ss).into_iter().map(|ss| Input { ss, ..i.clone() });
    let b = cut(&i.b).into_iter().map(|b| Input { b, ..i.clone() });
    xs.chain(ss).chain(b).chain(fs).collect()
}

fn compared(check: &Check, inputs: Vec<Input>) -> roracle::CheckReport<Input, Rc<Vec<u8>>> {
    let mut group = OracleGroup::new(check.name);
    inputs.into_iter().enumerate().for_each(|(k, input)| { group.case(k.to_string(), input); });
    group
        .reference("original", |i: &Input| {
            let mut out = Out::default();
            (check.run)(i, &mut out);
            Observation::value(Rc::new(out.0))
        })
        .test_function("blood", |i: &Input| match port(check.name, i, 1) {
            Ok((out, _)) => Observation::value(Rc::new(out)),
            Err(message) => Observation::Error { message },
        });
    group.check().unwrap()
}

/// `count` 個の入力で比べる。食い違ったら、入力を縮めてから見せる。
fn verify(check: &Check, count: usize) -> serde_json::Value {
    let mut dice = Dice::new(99);
    let inputs: Vec<_> = (0..count).map(|k| (check.make)(&mut dice, k.min(LARGEST))).collect();
    let (mut bytes, mut wrong, mut first) = (0, 0, None);
    // 出力をためすぎないよう、100 個ずつ比べる。
    for some in inputs.chunks(100) {
        let report = compared(check, some.to_vec());
        bytes += report.cases.iter().map(|c| match &c.reference { Observation::Value { value } => value.len(), _ => 0 }).sum::<usize>();
        wrong += report.cases.iter().filter(|c| c.comparisons[0].status != Status::Matched).count();
        if wrong > 0 && first.is_none() { first = Some(report) }
    }
    let Some(mut report) = first else {
        return serde_json::json!({"name": check.name, "status": Status::Matched, "cases": count, "bytes": bytes});
    };
    while let Some(at) = report.cases.iter().position(|c| c.comparisons[0].status != Status::Matched) {
        let found = report.cases.swap_remove(at);
        // 小さい順に並んでいないので、いちばん多く抜いたものから 1 つだけ採り、また縮める。
        let next = smaller(&found.case.input).into_iter().find_map(|i| {
            let one = compared(check, vec![i]);
            (one.status != Status::Matched).then_some(one)
        });
        match next {
            Some(next) => report = next,
            None => {
                let show = |o: &Observation<Rc<Vec<u8>>>| match o {
                    Observation::Value { value } => String::from_utf8_lossy(value).split_terminator('\n').collect::<Vec<_>>().join(" "),
                    Observation::Error { message } => message.clone(),
                    _ => String::new(),
                };
                let i = &found.case.input;
                return serde_json::json!({
                    "name": check.name, "status": found.comparisons[0].status, "cases": count, "wrong": wrong,
                    "input": format!("xs={:?} ss={:?} b={:?} fs={:?} s={:?} n={}", i.xs, i.ss, i.b, i.fs, i.s, i.n),
                    "rust": show(&found.reference), "blood": show(&found.comparisons[0].actual),
                });
            }
        }
    }
    unreachable!("縮めた入力は必ず食い違う")
}

/// 入力の大きさの上限。
const LARGEST: usize = 400;

trait ReferenceLen {
    fn reference_len(&self) -> usize;
}
impl ReferenceLen for roracle::CaseReport<(), Rc<Vec<u8>>> {
    fn reference_len(&self) -> usize {
        match &self.reference { Observation::Value { value } => value.len(), _ => 0 }
    }
}

/// 引数は、計測の回数と、測るパッケージの名前か場面の名前。名前がなければ全部を測る。
/// 先頭が check なら、測る代わりに、続く数だけ乱数の入力を作って比べる。
fn main() {
    let mut args = std::env::args().skip(1).peekable();
    let checking = args.next_if_eq("check").is_some();
    let samples = args.next().and_then(|n| n.parse().ok()).expect("samples");
    let only: Vec<String> = args.collect();
    if checking {
        for one in structs::checks().into_iter().chain(indexes::checks()) {
            let package = one.name.split('.').next().unwrap();
            if only.is_empty() || only.iter().any(|o| o == package || o == one.name) {
                println!("{}", verify(&one, samples as usize));
            }
        }
        return;
    }
    for bench in [basic::all(), crypto::all(), data::all(), formats::all(), strings::all(), structs::all(), indexes::all(), structures::all(), media::all(), web::all()].into_iter().flatten() {
        let package = bench.name.split('.').next().unwrap();
        if only.is_empty() || only.iter().any(|o| o == package || o == bench.name) {
            println!("{}", measure(&bench, samples));
        }
    }
}
