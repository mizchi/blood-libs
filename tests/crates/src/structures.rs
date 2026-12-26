//! データ構造
use crate::{row, Case};

/// 値のないことを 99 で表す。入力の値はそれより小さい。
fn maybe(x: Option<u64>) -> u64 { x.unwrap_or(99) }
fn seen(x: Option<&u64>) -> u64 { maybe(x.copied()) }
fn list<'a>(xs: impl IntoIterator<Item = &'a u64>) -> String { row(xs.into_iter().copied()) }

fn lists(c: &Case) -> String {
    let mut out = String::new();
    let mut l: dlv_list::VecList<u64> = dlv_list::VecList::new();
    let mut made = vec![];
    for s in c.xs.chunks_exact(3) {
        let x = made.len() as u64;
        let mut result = 0;
        if s[0] < 2 || made.is_empty() {
            made.push(if s[0] == 0 { l.push_front(x) } else { l.push_back(x) });
        } else {
            let (a, b) = (made[s[1] as usize % made.len()], made[s[2] as usize % made.len()]);
            let there = l.get(a).is_some();
            let both = there && l.get(b).is_some();
            match s[0] {
                2 => if there { made.push(l.insert_after(a, x)) },
                3 => if there { made.push(l.insert_before(a, x)) },
                4 | 5 => result = maybe(l.remove(a)),
                6 | 7 => {
                    result = both as u64;
                    if both && a != b { if s[0] == 6 { l.move_after(a, b) } else { l.move_before(a, b) } }
                }
                8 => result = maybe(if s[1] % 2 == 0 { l.pop_front() } else { l.pop_back() }),
                _ => l.retain(|y| *y % 5 != s[2] % 5),
            }
            let (next, prev) = (l.get_next_index(a).map(|h| seen(l.get(h))), l.get_previous_index(a).map(|h| seen(l.get(h))));
            out += &row([result, seen(l.get(a)), maybe(next), maybe(prev)]);
        }
        out += &row([l.len() as u64, seen(l.front()), seen(l.back())]);
        out += &list(&l);
    }
    out
}

mod segments {
    use ac_library::{LazySegtree, MapMonoid, Monoid, Segtree};
    use crate::{row, Case};

    /// 合計・最小・最大・個数
    pub type Stats = (i64, i64, i64, i64);
    fn of(x: i64) -> Stats { (x, x, x, 1) }
    struct Joined;
    impl Monoid for Joined {
        type S = Stats;
        fn identity() -> Stats { (0, i64::MAX, i64::MIN, 0) }
        fn binary_operation(a: &Stats, b: &Stats) -> Stats { (a.0 + b.0, a.1.min(b.1), a.2.max(b.2), a.3 + b.3) }
    }
    struct Add;
    impl MapMonoid for Add {
        type M = Joined;
        type F = i64;
        fn identity_map() -> i64 { 0 }
        fn mapping(f: &i64, x: &Stats) -> Stats { if x.3 == 0 { *x } else { (x.0 + f * x.3, x.1 + f, x.2 + f, x.3) } }
        fn composition(f: &i64, g: &i64) -> i64 { f + g }
    }
    struct Assign;
    impl MapMonoid for Assign {
        type M = Joined;
        type F = Option<i64>;
        fn identity_map() -> Option<i64> { None }
        fn mapping(f: &Option<i64>, x: &Stats) -> Stats { match f { Some(f) if x.3 > 0 => (f * x.3, *f, *f, x.3), _ => *x } }
        fn composition(f: &Option<i64>, g: &Option<i64>) -> Option<i64> { f.or(*g) }
    }

    fn show(s: Stats) -> String { format!("[{},{},{}]", s.0, s.1, s.2) }

    pub fn segments(c: &Case) -> String {
        let mut out = String::new();
        let start: Vec<Stats> = c.ys.iter().map(|x| of(*x as i64 - 50)).collect();
        let mut t: Segtree<Joined> = start.clone().into();
        let mut add: LazySegtree<Add> = start.clone().into();
        let mut assign: LazySegtree<Assign> = start.into();
        let n = c.ys.len();
        let mut w = ac_library::FenwickTree::new(n, 0u64);
        for (i, x) in c.ys.iter().enumerate() { w.add(i, *x) }
        for s in c.xs.chunks_exact(4) {
            let (a, b) = (s[1] as usize % (n + 1), s[2] as usize % (n + 1));
            let (from, to, x) = (a.min(b), a.max(b), s[3] as i64 - 50);
            match s[0] {
                0 => if from < n {
                    t.set(from, of(x));
                    add.set(from, of(x));
                    assign.set(from, of(x));
                    w.add(from, s[3]);
                },
                1 | 2 => { add.apply_range(from..to, x); assign.apply_range(from..to, Some(x)) }
                3 => if from < n { add.apply(from, x) },
                _ => {}
            }
            out += &show(t.prod(from..to));
            out += &show(add.prod(from..to));
            out += &show(assign.prod(from..to));
            out += &show(add.all_prod());
            if from < n { out += &show(assign.get(from)) }
            out += &row([t.max_right(from, |y| y.2 <= x), add.max_right(from, |y| y.2 <= x), assign.max_right(from, |y| y.1 >= x)].map(|i| i as u64));
            out += &row([t.min_left(to, |y| y.2 <= x), add.min_left(to, |y| y.2 <= x), assign.min_left(to, |y| y.1 >= x)].map(|i| i as u64));
            let found = (0..n).find(|i| w.sum(0..i + 1) > s[3]).unwrap_or(n);
            out += &row([w.sum(from..to), w.accum(to), found as u64]);
        }
        out
    }
}

fn ranked(c: &Case) -> String {
    let mut out = String::new();
    let mut r: skiplist::SkipSet<u64> = c.ys.iter().copied().collect();
    for s in c.xs.chunks_exact(2) {
        let x = s[1];
        let result = match s[0] {
            0 => r.insert(x) as u64,
            1 => r.remove(&x) as u64,
            2 => maybe(r.get_by_index(x as usize).copied().and_then(|y| r.take(&y))),
            3 => maybe(r.first().copied().and_then(|y| r.take(&y))),
            4 => maybe(r.last().copied().and_then(|y| r.take(&y))),
            _ => { for y in x..x + 200 { r.insert(y * 3 % 1009); } r.len() as u64 }
        };
        let below = r.iter().take_while(|y| **y < x).count() as u64;
        out += &row([result, r.len() as u64, below, maybe(r.rank(&x).map(|i| i as u64)), r.contains(&x) as u64, seen(r.get_by_index(x as usize)), seen(r.first()), seen(r.last())]);
        for y in r.iter().skip(x as usize).take(3) { out += &format!("{y} ") }
    }
    out + &list(r.iter())
}

/// ほかの版がすべてそのまま残っていることも見るため、最後に全部の版を書き出す。
fn persistent_maps(c: &Case) -> String {
    let mut out = String::new();
    let mut made = vec![rpds::HashTrieMap::<u64, u64>::new()];
    for t in c.xs.chunks_exact(4) {
        let v = made[t[3] as usize % made.len()].clone();
        match t[0] {
            0..=2 => made.push(v.insert(t[1], t[2])),
            3 | 4 => made.push(v.remove(&t[1])),
            5 => made.push((0..t[2] * 10).fold(v.clone(), |m, i| m.insert((t[1] + i * 7) % 70, i))),
            _ => {}
        }
        let new = made.last().unwrap();
        out += &row([new.size() as u64, seen(new.get(&t[1])), v.contains_key(&t[2]) as u64]);
    }
    for v in &made {
        let mut all: Vec<_> = v.iter().collect();
        all.sort();
        for (k, x) in all { out += &format!("{k}-{x} ") }
        out += ";";
    }
    out
}

fn persistent_sorted(c: &Case) -> String {
    let mut out = String::new();
    let mut made = vec![rpds::RedBlackTreeMap::<u64, u64>::new()];
    for t in c.xs.chunks_exact(4) {
        let v = made[t[3] as usize % made.len()].clone();
        match t[0] {
            0..=2 => made.push(v.insert(t[1], t[2])),
            3 | 4 => made.push(v.remove(&t[1])),
            5 => made.push((0..t[2] * 10).fold(v.clone(), |m, i| m.insert((t[1] + i * 7) % 70, i))),
            _ => {}
        }
        let new = made.last().unwrap();
        let at = new.iter().nth(t[2] as usize);
        out += &row([new.size() as u64, seen(new.get(&t[1])), v.contains_key(&t[2]) as u64, new.range(..t[1]).count() as u64, seen(at.map(|e| e.0)), seen(at.map(|e| e.1))]);
        for (k, x) in new.range(t[1]..).take(3) { out += &format!("{k}-{x} ") }
    }
    for v in &made {
        for (k, x) in v { out += &format!("{k}-{x} ") }
        out += ";";
    }
    out
}

fn persistent_vectors(c: &Case) -> String {
    let mut out = String::new();
    let mut made = vec![rpds::Vector::<u64>::new()];
    let shorter = |v: &rpds::Vector<u64>| v.drop_last().unwrap_or_else(|| v.clone());
    for t in c.xs.chunks_exact(3) {
        let v = made[t[2] as usize % made.len()].clone();
        match t[0] {
            0 => made.push(v.push_back(t[1])),
            1 => made.push(v.set(t[1] as usize, 5).unwrap_or(v)),
            2 => made.push(shorter(&v)),
            3 => made.push((0..t[1] % 40).fold(v, |w, _| shorter(&w)).push_back(7)),
            4 => made.push(v.iter().skip(t[1] as usize % 40).copied().collect()),
            5 => made.push((0..t[1]).fold(v, |w, i| w.push_back(i + t[2]))),
            _ => {}
        }
        let new = made.last().unwrap();
        out += &row([new.len() as u64, seen(new.get(t[1] as usize)), seen(new.first())]);
    }
    for v in &made { out += &list(v) }
    out
}

fn suffixes(c: &Case) -> String {
    let order: Vec<usize> = divsufsort::sort(&c.p).into_parts().1.iter().map(|i| *i as usize).collect();
    let mut out = row(order.iter().map(|i| *i as u64));
    let shared = if order.is_empty() { vec![] } else { [&[0][..], &ac_library::lcp_array_arbitrary(&c.p, &order)].concat() };
    out += &row(shared.iter().map(|n| *n as u64));
    out += &row((0..c.p.len()).filter(|i| c.p[*i..].starts_with(&c.q)).map(|i| i as u64));
    // 終わりの印だけの行を先頭に置いた変換。
    let last = c.p.last().map(|b| *b as u64);
    out += &row(last.into_iter().chain(order.iter().filter(|i| **i > 0).map(|i| c.p[i - 1] as u64)));
    out + "same"
}

fn place(x: Option<usize>) -> u64 { maybe(x.map(|i| i as u64)) }

fn bits_of(c: &Case) -> String {
    use sucds::bit_vectors::{prelude::*, BitVector, Rank9Sel};
    let bits = || c.xs.iter().map(|x| *x == 1);
    let (b, plain) = (Rank9Sel::from_bits(bits()).select1_hints().select0_hints(), BitVector::from_bits(bits()));
    let mut out = String::new();
    for y in &c.ys {
        let y = *y as usize;
        out += &row([b.rank1(y), b.rank0(y), b.select1(y), b.select0(y), plain.successor1(y), plain.successor0(y), plain.predecessor1(y), plain.predecessor0(y)].map(place));
    }
    out + &row([b.num_ones() as u64, b.num_zeros() as u64])
}

fn elias(c: &Case) -> String {
    use sucds::{int_vectors::CompactVector, mii_sequences::EliasFanoBuilder};
    let top = (c.xs.last().unwrap() + 1).max(c.ys.iter().max().unwrap() + 1);
    let mut b = EliasFanoBuilder::new(top, c.xs.len()).unwrap();
    b.extend(c.xs.iter().copied()).unwrap();
    let e = b.build().enable_rank();
    let mut out = row((0..e.len()).map(|i| maybe(e.select(i))));
    for y in &c.ys { out += &row([place(e.rank(*y)), maybe(e.successor(*y)), maybe(e.predecessor(*y)), e.binsearch(*y).is_some() as u64, maybe(e.delta(*y as usize))]) }
    for x in e.iter(c.ys[0] as usize % (e.len() + 1)).take(50) { out += &format!("{x} ") }
    let p = CompactVector::from_slice(&c.xs);
    // crate は、0 だけの列にも 1 ビットずつ使う。
    out += &row([if c.xs.iter().all(|x| *x == 0) { 0 } else { p.width() as u64 }]);
    out + &row(p.iter())
}

fn wavelets(c: &Case) -> String {
    use sucds::{bit_vectors::Rank9Sel, char_sequences::WaveletMatrix, int_vectors::CompactVector};
    let w = WaveletMatrix::new(CompactVector::from_slice(&c.xs), Rank9Sel::new).unwrap();
    let mut out = row((0..w.len()).map(|i| maybe(w.access(i))));
    let mut parts = vec![];
    for y in c.ys.chunks_exact(4) {
        let (range, x, k) = (y[0] as usize..y[1] as usize, y[2], y[3] as usize);
        parts.push(range.clone());
        out += &row([place(w.rank(range.end, x)), place(w.rank_range(range.clone(), x)), place(w.select(k, x)), maybe(w.quantile(range.clone(), k)), c.xs[range].iter().filter(|z| **z < x).count() as u64]);
        out += &row(w.intersect(&parts, k).unwrap());
    }
    out
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "linked_list" => lists(c),
        "segment_tree" => segments::segments(c),
        "ranked_set" => ranked(c),
        "persistent_map" => persistent_maps(c),
        "persistent_sorted" => persistent_sorted(c),
        "persistent_vector" => persistent_vectors(c),
        "suffix_array" => suffixes(c),
        "rank_bits" => bits_of(c),
        "elias_fano" => elias(c),
        "wavelet" => wavelets(c),
        _ => return None,
    })
}
