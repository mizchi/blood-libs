//! データ構造・統計・幾何・言語タグ
use crate::{row, text, Case};

mod colours;
mod stats;
mod tags;

/// 値のないことを 99 で表す。入力の値はそれより小さい。
fn maybe(x: Option<u64>) -> u64 { x.unwrap_or(99) }

fn primes(c: &Case) -> String {
    use primal_check::*;
    let mut out = String::new();
    for &x in &c.xs {
        let (root, exponent) = as_perfect_power(x);
        let (prime, power) = as_prime_power(x).unwrap_or((0, 0));
        out += &row([miller_rabin(x) as u64, root, exponent as u64, prime, power as u64]);
    }
    // 素因数分解は crate にないので、素数の積を分解させ、元の素数に戻ることを見る。
    let mut ys = c.ys.clone();
    ys.sort();
    for run in ys.chunk_by(|a, b| a == b) {
        assert!(miller_rabin(run[0]));
        out += &row([run[0], run.len() as u64]);
    }
    out
}

fn bimaps(c: &Case) -> String {
    use bimap::{BiBTreeMap, Overwritten::*};
    let mut out = String::new();
    let mut m: BiBTreeMap<u64, String> = BiBTreeMap::new();
    for s in c.xs.chunks_exact(3) {
        let right = s[2].to_string();
        match s[0] {
            0 => out += &match m.insert(s[1], right.clone()) {
                Neither => "nothing".into(),
                Pair(..) => "same".into(),
                Left(_, r) => format!("left {r}"),
                Right(l, _) => format!("right {l}"),
                Both((_, r), (l, _)) => format!("both {r} {l}"),
            },
            1 => out += &m.insert_no_overwrite(s[1], right.clone()).is_ok().to_string(),
            2 => out += &m.remove_by_left(&s[1]).map_or("-".into(), |p| p.1),
            3 => out += &maybe(m.remove_by_right(&right).map(|p| p.0)).to_string(),
            4 => m.retain(|l, _| l % 3 != s[1] % 3),
            _ => if s[1] == 0 { m.clear() },
        }
        for (l, r) in &m { out += &format!(" {l}-{r}") }
        out += &row([m.len() as u64, m.is_empty() as u64, maybe(m.get_by_right(&right).copied())]);
        out += m.get_by_left(&s[1]).map_or("-", |r| r);
    }
    out
}

fn queues(c: &Case) -> String {
    let mut out = String::new();
    let mut q = priority_queue::PriorityQueue::new();
    for s in c.xs.chunks_exact(3) {
        let p = 100 * s[2] + s[1];
        let old = q.get_priority(&s[1]).copied();
        out += &match s[0] {
            0 => row([maybe(q.push(s[1], p))]),
            1 => row([maybe(q.change_priority(&s[1], p))]),
            2 => { q.push_increase(s[1], p); row([old.map_or(1, |x| (x < p) as u64)]) }
            3 => { q.push_decrease(s[1], p); row([old.map_or(1, |x| (x > p) as u64)]) }
            4 => row([maybe(q.remove(&s[1]).map(|e| e.1))]),
            _ => { let (key, priority) = q.pop().unwrap_or((99, 99)); row([key, priority]) }
        };
        out += &row([q.len() as u64, q.is_empty() as u64, maybe(q.peek().map(|e| *e.0)), maybe(q.get_priority(&s[1]).copied())]);
    }
    out + &row(q.into_sorted_vec())
}

fn ranges(c: &Case) -> String {
    let mut out = String::new();
    let mut m = rangemap::RangeMap::<u64, u64>::new();
    let mut closed = rangemap::RangeInclusiveMap::<u8, u64>::new();
    let (mut a, mut b) = (rangemap::RangeSet::<u64>::new(), rangemap::RangeSet::<u64>::new());
    for s in c.xs.chunks_exact(4) {
        let (r, value) = (s[1]..s[2], s[3]);
        let (first, last) = ((235 + s[1]) as u8, (235 + s[2]) as u8);
        // Rust 版は、空の範囲を渡すと panic する。
        let good = s[1] < s[2];
        match s[0] {
            0 => {
                if good { m.remove(r.clone()); a.remove(r.clone()); b.remove(r.clone()) }
                if first <= last { closed.remove(first..=last) }
            }
            1 => if value == 0 { m.clear() },
            k => {
                if first <= last { closed.insert(first..=last, value) }
                if good {
                    m.insert(r.clone(), value);
                    if k % 2 == 0 { a.insert(r.clone()) } else { b.insert(r.clone()) }
                }
            }
        }
        for (r, v) in m.iter() { out += &row([r.start, r.end, *v]) }
        for (r, v) in closed.iter() { out += &row([*r.start() as u64, *r.end() as u64, *v]) }
        out += &row([m.len() as u64, m.is_empty() as u64, closed.len() as u64, a.len() as u64, a.is_empty() as u64, a.contains(&s[1]) as u64]);
        if let Some((r, v)) = m.get_key_value(&s[1]) { out += &row([r.start, r.end, *v]) }
        if let Some((r, v)) = closed.get_key_value(&first) { out += &row([*r.start() as u64, *r.end() as u64, *v]) }
        out += "overlap";
        if good { for (r, v) in m.overlapping(&r) { out += &row([r.start, r.end, *v]) } }
        out += "gaps";
        if good { for g in m.gaps(&r) { out += &row([g.start, g.end]) } }
        if first <= last { for g in closed.gaps(&(first..=last)) { out += &row([*g.start() as u64, *g.end() as u64]) } }
        if good { for g in a.gaps(&r) { out += &row([g.start, g.end]) } }
        out += "sets";
        // Rust 版の union は、接しているだけの範囲をつながずに返す。集合に入れ直すとつながる。
        for r in a.union(&b).collect::<rangemap::RangeSet<_>>().iter() { out += &row([r.start, r.end]) }
        for r in a.intersection(&b) { out += &row([r.start, r.end]) }
    }
    out
}

#[derive(Copy, Clone, Debug, PartialEq)]
struct Var(u32);
impl ena::unify::UnifyKey for Var {
    type Value = Option<Kind>;
    fn index(&self) -> u32 { self.0 }
    fn from_index(u: u32) -> Self { Var(u) }
    fn tag() -> &'static str { "Var" }
}
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
struct Kind(u64);
impl ena::unify::EqUnifyValue for Kind {}

fn unions(c: &Case) -> String {
    let mut out = String::new();
    let mut u = ena::unify::InPlaceUnificationTable::<Var>::new();
    let mut open = vec![];
    let value = |x: u64| if x == 0 { None } else { Some(Kind(x)) };
    let told = |r: Result<(), (Kind, Kind)>| if r.is_ok() { "ok" } else { "clash" };
    u.new_key(None);
    for s in c.xs.chunks_exact(3) {
        let n = u.len() as u64;
        let (i, j) = (Var((s[1] % n) as u32), Var((s[2] % n) as u32));
        match s[0] {
            0 => out += &row([u.new_key(value(s[2] % 4)).0 as u64]),
            1 | 2 | 3 => out += told(u.unify_var_var(i, j)),
            4 => out += told(u.unify_var_value(i, value(s[2] % 4))),
            5 => open.push(u.snapshot()),
            6 => if let Some(snapshot) = open.pop() {
                out += &row([u.vars_since_snapshot(&snapshot).start.0 as u64]);
                u.rollback_to(snapshot)
            },
            _ => if let Some(snapshot) = open.pop() { u.commit(snapshot) },
        }
        let n = u.len() as u64;
        out += &row([n, 0, u.unioned(Var((s[1] % n) as u32), Var((s[2] % n) as u32)) as u64]);
    }
    for k in 0..u.len() as u32 { out += &row([u.find(Var(k)).0 as u64, maybe(u.probe_value(Var(k)).map(|v| v.0))]) }
    out
}

fn interned(c: &Case) -> String {
    use string_interner::{DefaultBackend, StringInterner, Symbol, symbol::SymbolU32};
    let mut out = String::new();
    let mut names = StringInterner::<DefaultBackend>::default();
    for s in &c.ss {
        let known = names.get(s).map(|id| id.to_usize() as u64);
        out += &row([maybe(known), names.get_or_intern(s).to_usize() as u64, names.len() as u64, 0]);
    }
    for id in 0..=names.len() { out += &names.resolve(SymbolU32::try_from_usize(id).unwrap()).map_or("-".into(), text) }
    out
}

type Hdr = hdrhistogram::Histogram<u64>;

fn hdr_bytes(h: &Hdr) -> Vec<u8> {
    use hdrhistogram::serialization::{Serializer, V2Serializer};
    let mut out = vec![];
    V2Serializer::new().serialize(h, &mut out).unwrap();
    out
}

fn put_hdr(h: &Hdr, probes: &[u64]) -> String {
    // 引き算で空になった後、Rust 版の最大値は 0 に戻りきらない。
    let max = if h.is_empty() { 0 } else { h.max() };
    let mut out = row([h.len(), h.min(), max, h.mean().to_bits(), h.stdev().to_bits()]);
    out += &row([0.0, 0.001, 0.25, 0.5, 0.9, 0.99, 0.9999, 1.0].map(|q| h.value_at_quantile(q)));
    for &v in probes {
        // Rust 版は範囲を超えた値を最後の枠に丸めて数える。範囲の外にはないので 0 が正しい。
        let between = if v > max { 0 } else { h.count_between(v, v * 2) };
        out += &row([h.quantile_below(v).to_bits(), between, h.lowest_equivalent(v), h.highest_equivalent(v)]);
    }
    for v in h.iter_recorded() { out += &row([v.value_iterated_to(), v.count_at_value()]) }
    // 空のとき、Rust 版は 0/0 を比べる枝に入って何も返さない。
    let mut seen = 0;
    for p in h.iter_quantiles(3) {
        seen += p.count_since_last_iteration();
        out += &row([p.quantile_iterated_to().to_bits(), p.value_iterated_to(), seen]);
    }
    out + &row(hdr_bytes(h).into_iter().map(u64::from))
}

fn hdr(c: &Case) -> Option<String> {
    use hdrhistogram::serialization::{Deserializer, Serializer, V2DeflateSerializer};
    let made = |xs: &[u64]| if xs[0] == 0 { Hdr::new(xs[2] as u8).ok() } else { Hdr::new_with_bounds(xs[0], xs[1], xs[2] as u8).ok() };
    let mut h = made(&c.xs)?;
    let mut other = made(&c.xs[3..])?;
    let mut out = String::new();
    for i in 6..c.xs.len() {
        let v = c.xs[i];
        let done = match i % 5 {
            0 => h.record_correct(v, c.n as u64),
            1 => h.record_n(v, i as u64),
            2 => other.record(v),
            _ => h.record(v),
        };
        out += if done.is_ok() { "+" } else { "x" };
        if i % 7 == 0 && c.xs[0] > 0 { h.saturating_record(v) }
    }
    out += &put_hdr(&h, &c.ys);
    if c.n % 2 == 0 {
        out += if h.add(&other).is_ok() { "merged" } else { "too big" };
        out += &put_hdr(&h, &c.ys);
    }
    // Rust 版は、足りないと分かった所までを引いたまま失敗する。
    let mut less = h.clone();
    if less.subtract(&other).is_ok() { h = less; out += "less" } else { out += "negative" }
    out += &put_hdr(&h, &c.ys);
    let mut packed = vec![];
    V2DeflateSerializer::new().serialize(&h, &mut packed).unwrap();
    let back: Hdr = Deserializer::new().deserialize(&mut &packed[..]).unwrap();
    out += &(hdr_bytes(&back) == hdr_bytes(&h)).to_string();
    h.clear();
    Some(out + &row([h.len(), h.value_at_quantile(0.5)]))
}

fn atlas(c: &Case) -> String {
    use etagere::{size2, AllocatorOptions, AtlasAllocator};
    let y = |i: usize| c.ys[i] as i32;
    let options = AllocatorOptions { alignment: size2(y(2), y(3)), vertical_shelves: y(4) == 1, num_columns: y(5) };
    let mut a = AtlasAllocator::with_options(size2(y(0), y(1)), &options);
    let mut live = vec![];
    let mut out = String::new();
    for s in c.xs.chunks_exact(3) {
        if s[0] < 5 {
            match a.allocate(size2(s[1] as i32, s[2] as i32)) {
                Some(got) => {
                    live.push(got.id);
                    let r = got.rectangle;
                    out += &row([r.min.x, r.min.y, r.width(), r.height()].map(|x| x as u64));
                }
                None => out += "full",
            }
        } else if s[0] == 9 && s[1] % 8 == 0 {
            a.clear();
            live.clear();
        } else if !live.is_empty() {
            a.deallocate(live.remove((s[1] as usize * 64 + s[2] as usize) % live.len()));
            out += "true";
        }
        out += &row([a.allocated_space() as u64, a.is_empty() as u64]);
    }
    out
}

macro_rules! trees {
    ($name:ident, $d:literal) => {
        fn $name(c: &Case) -> String {
            use rstar::{primitives::{GeomWithData, Rectangle}, RTree, RTreeObject};
            type Item = GeomWithData<Rectangle<[f64; $d]>, u64>;
            let item = |s: &[u64], id: u64| -> Item {
                let low = std::array::from_fn(|k| s[k + 1] as f64 / 4.0);
                let high = std::array::from_fn(|k| low[k] + s[k + 4] as f64 / 4.0);
                GeomWithData::new(Rectangle::from_corners(low, high), id)
            };
            let steps: Vec<&[u64]> = c.xs.chunks_exact(7).collect();
            let mut live: Vec<Item> = (0..c.n).map(|k| item(steps[k], k as u64)).collect();
            let mut t = RTree::bulk_load(live.clone());
            let mut made = c.n as u64;
            let mut out = String::new();
            let values = |found: Vec<&Item>| {
                let mut all: Vec<u64> = found.iter().map(|x| x.data).collect();
                all.sort();
                row(all)
            };
            for s in &steps[c.n..] {
                let b = item(s, made);
                match s[0] {
                    0..=2 => {
                        t.insert(b);
                        live.push(b);
                        made += 1;
                    }
                    3 | 4 => {
                        if !live.is_empty() {
                            let gone = live.remove(s[1] as usize * 31 % live.len());
                            out += "held ";
                            out += &row([t.remove(&gone).unwrap().data, t.remove(&gone).is_none() as u64]);
                        }
                    }
                    5 => out += &values(t.locate_in_envelope_intersecting(b.envelope()).collect()),
                    6 => out += &values(t.locate_in_envelope(b.envelope()).collect()),
                    _ => {
                        let limit = if s[5] == 0 { f64::INFINITY } else { (s[5] as f64 / 4.0).powi(2) };
                        let near = t.nearest_neighbor_iter_with_distance_2(b.geom().lower()).take_while(|x| x.1 <= limit);
                        out += &row(near.take(s[4] as usize).map(|x| x.1.to_bits()));
                    }
                }
                out += &row([t.size() as u64, (t.size() == 0) as u64]);
            }
            out
        }
    };
}
trees!(trees2, 2);
trees!(trees3, 3);

fn ropes(c: &Case) -> String {
    use ropey::Rope;
    let mut r = Rope::from_str(&c.ss[0]);
    let mut out = String::new();
    for s in c.xs.chunks_exact(4) {
        let (a, b, piece) = (s[1] as usize, s[2] as usize, &c.ss[s[3] as usize]);
        let done = match s[0] {
            0 | 1 => r.try_insert(a, piece).is_ok(),
            2 => r.try_remove(a..b).is_ok(),
            // replace は、消してから入れるのと同じ。
            3 => r.try_remove(a..b).is_ok() && r.try_insert(a, piece).is_ok(),
            4 => r.try_split_off(a).map(|mut tail| {
                let mut other = Rope::from_str(piece);
                if b % 2 == 0 {
                    other.append(tail);
                    r.append(other);
                } else {
                    tail.append(other);
                    r.append(tail);
                }
            }).is_ok(),
            5 => r.get_slice(a..b).map(|x| out += &format!("<{}>", text(&x.to_string()))).is_some(),
            _ => r.get_line(a).map(|x| out += &format!("<{}>", text(&x.to_string()))).is_some(),
        };
        if !done { out += "error" }
        out += &row([r.len_bytes(), r.len_chars(), r.len_utf16_cu(), r.len_lines()].map(|x| x as u64));
        let chars = [r.try_byte_to_char(a), Ok(a), r.try_utf16_cu_to_char(a), r.try_line_to_char(a)];
        for (from, k) in chars.into_iter().enumerate() {
            let to = |k: usize| {
                let line = if from == 0 { r.try_byte_to_line(a) } else { r.try_char_to_line(k) };
                Ok::<_, ropey::Error>([r.try_char_to_byte(k)?, k, r.try_char_to_utf16_cu(k)?, line?])
            };
            out += &row(k.and_then(to).unwrap_or([1 << 40; 4]).map(|x| x as u64));
        }
    }
    out + &text(&r.to_string())
}

fn layout(c: &Case) -> String {
    use cassowary::{strength::REQUIRED, Constraint, Expression, RelationalOperator::*, Solver, Term, Variable};
    struct Asked { constraint: Constraint, edit: Option<Variable>, bound: f64 }
    fn again(asked: &[Asked]) -> Solver {
        let mut s = Solver::new();
        for a in asked {
            match a.edit {
                Some(v) => {
                    s.add_edit_variable(v, a.constraint.strength()).unwrap();
                    s.suggest_value(v, a.bound).unwrap();
                }
                None => s.add_constraint(a.constraint.clone()).unwrap(),
            }
        }
        s
    }
    let mut s = Solver::new();
    let vars: Vec<Variable> = (0..c.n).map(|_| Variable::new()).collect();
    let mut told: std::collections::HashMap<Variable, f64> = Default::default();
    let mut asked: Vec<Asked> = vec![];
    let mut out = String::new();
    let new = |v: Variable, k: f64| Term { variable: v, coefficient: k };
    for (x, f) in c.xs.chunks_exact(5).zip(c.fs.chunks_exact(5)) {
        let v = vars[x[2] as usize];
        match x[0] {
            0..=3 => {
                let terms = (0..3).filter(|&k| f[k] != 0.0).map(|k| new(vars[x[2 + k] as usize], f[k])).collect();
                let relation = [LessOrEqual, GreaterOrEqual, Equal][x[1] as usize];
                let constraint = Constraint::new(Expression::new(terms, -f[3]), relation, f[4]);
                if s.add_constraint(constraint.clone()).is_ok() {
                    out += "ok";
                    asked.push(Asked { constraint, edit: None, bound: f[3] });
                } else {
                    out += "clash";
                    // Rust 版は、断った制約の跡を残す。残った制約だけで作り直す。
                    s = again(&asked);
                }
            }
            4 => {
                let at = (x[2] * 7 + x[3]) as usize;
                if at < asked.len() && asked[at].edit.is_none() {
                    let gone = asked.remove(at).constraint;
                    out += &format!("{} {}", s.remove_constraint(&gone).is_ok(), s.remove_constraint(&gone).is_ok());
                }
            }
            5 | 6 => {
                if f[4] < REQUIRED {
                    let old = asked.iter().position(|a| a.edit == Some(v)).map(|at| asked.remove(at));
                    let strength = old.map_or(f[4], |a| a.constraint.strength());
                    if !s.has_edit_variable(&v) { s.add_edit_variable(v, strength).unwrap() }
                    let constraint = Constraint::new(Expression::from_term(new(v, 1.0)), Equal, strength);
                    asked.push(Asked { constraint, edit: Some(v), bound: f[3] });
                    // Rust 版は、満たせるのに失敗することがある。
                    if s.suggest_value(v, f[3]).is_err() { s = again(&asked) }
                    out += "suggested";
                } else {
                    out += "bad";
                }
            }
            _ => {
                out += &s.remove_edit_variable(v).is_ok().to_string();
                asked.retain(|a| a.edit != Some(v));
            }
        }
        // 作り直すと変化の記録が途切れるので、値は直に読む。
        s.fetch_changes();
        for &v in &vars { told.insert(v, s.get_value(v)); }
        let (mut soft, mut hard) = (0.0, 0.0f64);
        for a in &asked {
            let e = a.constraint.expr();
            let bound = if a.edit.is_some() { -a.bound } else { e.constant };
            let sum: f64 = bound + e.terms.iter().map(|t| told[&t.variable] * t.coefficient).sum::<f64>();
            let off = match a.constraint.op() { LessOrEqual => sum.max(0.0), Equal => sum.abs(), GreaterOrEqual => (-sum).max(0.0) };
            if a.constraint.strength() < REQUIRED { soft += off * a.constraint.strength() } else { hard = hard.max(off) }
        }
        out += &row([soft.to_bits(), (hard < 0.000001) as u64]);
        out += &row(vars.iter().map(|v| told[v].to_bits()));
    }
    out
}

struct Words;
impl bm25::Tokenizer for Words {
    fn tokenize(&self, text: &str) -> Vec<String> { text.split(' ').filter(|w| !w.is_empty()).map(String::from).collect() }
}

fn ranked(c: &Case) -> String {
    use bm25::{Document, SearchEngineBuilder, Tokenizer};
    let mut held: std::collections::BTreeMap<u64, String> = Default::default();
    let mut made = 0;
    let mut out = String::new();
    for (x, text) in c.xs.chunks_exact(2).zip(&c.ss) {
        match x[0] {
            0 | 1 => {
                held.insert(made, text.clone());
                out += &row([made]);
                made += 1;
            }
            2 => out += &held.remove(&x[1]).is_some().to_string(),
            _ => {
                // Rust 版は平均の長さを途中で変えられないので、探すたびに作り直す。
                let documents: Vec<_> = held.iter().map(|(id, text)| Document::new(*id, text)).collect();
                let builder = SearchEngineBuilder::<u64, u64, Words>::with_tokenizer_and_documents(Words, documents);
                let builder = builder.k1(c.fs[0] as f32).b(c.fs[1] as f32);
                let engine = if c.fs[2] > 0.0 { builder.avgdl(c.fs[2] as f32) } else { builder }.build();
                let mut hits: Vec<(u64, f64)> = engine.search(text, x[1] as usize * 9).into_iter().map(|h| (h.document.id, h.score as f64)).collect();
                assert!(hits.is_empty() || !Words.tokenize(text).is_empty());
                if x[1] > 9 { hits.sort_by_key(|h| h.0) }
                for h in hits { out += &if x[1] > 9 { row([h.0, h.1.to_bits()]) } else { row([h.1.to_bits()]) } }
            }
        }
        out += &row([held.len() as u64]);
    }
    out
}

fn signs(c: &Case) -> String {
    use robust::*;
    let f: Vec<f64> = c.xs.iter().map(|&x| f64::from_bits(x)).collect();
    let p = |k: usize| Coord { x: f[2 * k], y: f[2 * k + 1] };
    let q = |k: usize| Coord3D { x: f[3 * k], y: f[3 * k + 1], z: f[3 * k + 2] };
    let found = if c.n == 2 {
        [orient2d(p(0), p(1), p(2)), incircle(p(0), p(1), p(2), p(3))]
    } else {
        [orient3d(q(0), q(1), q(2), q(3)), insphere(q(0), q(1), q(2), q(3), q(4))]
    };
    found.iter().map(|x| row([(*x > 0.0) as u64, (*x < 0.0) as u64, x.to_bits()])).collect()
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "primes" => primes(c),
        "bimap" => bimaps(c),
        "priority_queue" => queues(c),
        "rangemap" => ranges(c),
        "union_find" => unions(c),
        "interner" => interned(c),
        "hdr" => hdr(c).unwrap_or("error".into()),
        "hdr.decode" => match hdrhistogram::serialization::Deserializer::new().deserialize::<u64, _>(&mut &c.p[..]) {
            Ok(h) => put_hdr(&h, &[]),
            Err(_) => "error".into(),
        },
        "atlas" => atlas(c),
        "rope" => ropes(c),
        "cassowary" | "cassowary.fixed" => layout(c),
        "bm25" => ranked(c),
        "robust" => signs(c),
        "special" => stats::special(c),
        "lab" => colours::lab(c),
        "langid" => tags::langid(c),
        "stats" => stats::stats(c),
        "rtree.2" => trees2(c),
        "rtree.3" => trees3(c),
        _ => return None,
    })
}
