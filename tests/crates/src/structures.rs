//! データ構造
use crate::{row, Case};

/// 値のないことを 99 で表す。入力の値はそれより小さい。
fn maybe(x: Option<u64>) -> u64 { x.unwrap_or(99) }
fn seen(x: Option<&u64>) -> u64 { maybe(x.copied()) }
fn list<'a>(xs: impl IntoIterator<Item = &'a u64>) -> String { row(xs.into_iter().copied()) }

fn litemaps(c: &Case) -> String {
    let mut out = String::new();
    let mut m: litemap::LiteMap<u64, u64> = litemap::LiteMap::new();
    for s in c.xs.chunks_exact(3) {
        let result = match s[0] {
            0 | 1 => maybe(m.insert(s[1], s[2])),
            2 => m.try_insert(s[1], s[2]).is_none() as u64,
            3 => maybe(m.remove(&s[1])),
            4 => { m.retain(|k, v| (k + *v) % 4 != s[2] % 4); m.len() as u64 }
            5 => m.get_mut(&s[1]).map(|v| *v += s[2]).is_some() as u64,
            _ => { m.extend_from_litemap((0..s[1] % 5).map(|i| ((s[1] + s[2] * i) % 17, i)).collect()); m.len() as u64 }
        };
        out += &row([result, m.keys().filter(|k| **k < s[2]).count() as u64, maybe(m.keys().position(|k| *k == s[1]).map(|i| i as u64)), seen(m.get(&s[1]))]);
        for (k, v) in m.iter() { out += &format!("{k}-{v} ") }
    }
    out
}

fn rings(c: &Case) -> String {
    use arraydeque::{ArrayDeque, Saturating, Wrapping};
    let mut out = String::new();
    let mut r: ArrayDeque<u64, 5, Saturating> = ArrayDeque::new();
    // 上書きする方の操作だけ、別の型に移し替えて行う。
    fn forced(r: &mut ArrayDeque<u64, 5, Saturating>, f: impl Fn(&mut ArrayDeque<u64, 5, Wrapping>) -> Option<u64>) -> Option<u64> {
        let mut w: ArrayDeque<u64, 5, Wrapping> = r.iter().copied().collect();
        let old = f(&mut w);
        *r = w.into_iter().collect();
        old
    }
    for s in c.xs.chunks_exact(2) {
        let (x, i) = (s[1], s[1] as usize);
        let result = match s[0] {
            0 => r.push_back(x).is_ok() as u64,
            1 => r.push_front(x).is_ok() as u64,
            2 => maybe(forced(&mut r, |w| w.push_back(x))),
            3 => maybe(forced(&mut r, |w| w.push_front(x))),
            4 => maybe(r.pop_back()),
            5 => maybe(r.pop_front()),
            6 => if i <= r.len() { r.insert(i, 50 + x).is_ok() as u64 } else { 7 },
            7 => maybe(r.remove(i)),
            8 => { r.retain(|y| y % 3 != x % 3); r.len() as u64 }
            9 => { if i < r.len() { let last = r.len() - 1; r.swap(i, last) } maybe(r.get_mut(i + 1).map(|y| std::mem::replace(y, 70))) }
            _ => { if x == 0 { r.clear() } r.len() as u64 }
        };
        out += &row([result, r.len() as u64, r.is_full() as u64, seen(r.front()), seen(r.back()), seen(r.get(i))]);
        out += &list(&r);
    }
    out
}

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

fn multimaps(c: &Case) -> String {
    use ordered_multimap::{list_ordered_multimap::KeyWrapper, ListOrderedMultimap};
    let mut out = String::new();
    let mut m: ListOrderedMultimap<u64, u64> = ListOrderedMultimap::new();
    fn pair(p: Option<(KeyWrapper<'_, u64>, u64)>) -> String {
        let (k, v) = p.map_or((99, 99), |(k, v)| (match k { KeyWrapper::Borrowed(k) => *k, KeyWrapper::Owned(k) => k }, v));
        row([k, v])
    }
    for s in c.xs.chunks_exact(3) {
        let (k, v) = (s[1], s[2]);
        match s[0] {
            0..=2 => out += &row([m.append(k, v) as u64]),
            3 => out += &row([maybe(m.insert(k, v))]),
            4 => out += &row([maybe(m.remove(&k))]),
            5 => out += &row(m.remove_all(&k)),
            6 => out += &pair(m.pop_front()),
            7 => out += &pair(m.pop_back()),
            // 同じ鍵の隣り合う値を一度に消すと crate は panic するので、1 つずつ消す。
            8 => while let Some(i) = m.iter().position(|(a, b)| (a + b) % 3 == v % 3) {
                let mut at = 0..;
                m.retain(|_, _| at.next() != Some(i));
            },
            _ => if v == 0 { m.clear() },
        }
        out += &row([m.values_len() as u64, m.keys_len() as u64, m.get_all(&k).count() as u64, seen(m.get(&k)), m.contains_key(&v) as u64]);
        out += &list(m.get_all(&k));
        for (a, b) in m.iter() { out += &format!("{a}-{b} ") }
        for a in m.keys() { out += &format!("{a} ") }
    }
    out
}

fn hashbags(c: &Case) -> String {
    use hashbag::HashBag;
    let mut out = String::new();
    let mut bags: [HashBag<u64>; 2] = [HashBag::new(), HashBag::new()];
    fn show(items: impl Iterator<Item = (u64, usize)>) -> String {
        let mut all: Vec<_> = items.filter(|x| x.1 > 0).collect();
        all.sort();
        let mut out: String = all.iter().map(|(x, n)| format!("{x}*{n} ")).collect();
        out += &row([all.iter().map(|x| x.1 as u64).sum(), all.len() as u64]);
        out
    }
    for s in c.xs.chunks_exact(4) {
        let (bag, x, n) = (&mut bags[s[0] as usize], s[2], s[3] as usize);
        let before = bag.contains(&x);
        let result = match s[1] {
            0 => bag.insert(x),
            1 => if n == 0 { before } else { bag.insert_many(x, n) },
            2 => bag.remove(&x),
            // 残りの数を返すので、前の数は別に見る。
            3 => { bag.remove_up_to(&x, n); before }
            4 => bag.take_all(&x).map_or(0, |t| t.1),
            _ => { bag.retain(|y, m| if *y == x { n } else { m }); 0 }
        };
        out += &row([result as u64, bag.contains(&x) as u64]);
        out += &show(bag.set_iter().map(|(x, n)| (*x, n)));
        assert_eq!((bag.len(), bag.set_len()), (bag.set_iter().map(|x| x.1).sum(), bag.set_iter().count()));
    }
    let [a, b] = &bags;
    out += &show(a.outer_join(b).map(|(x, m, n)| (*x, m + n)));
    out += &show(a.outer_join(b).map(|(x, m, n)| (*x, m.max(n))));
    out += &show(a.outer_join(b).map(|(x, m, n)| (*x, m.min(n))));
    out += &show(a.difference(b).map(|(x, n)| (*x, n)));
    out += &row([a.outer_join(b).all(|(_, m, n)| m <= n) as u64, 1, (a == b) as u64]);
    out
}

fn grids(c: &Case) -> String {
    let mut out = String::new();
    let mut g: grid::Grid<u64> = grid::Grid::new(0, 0);
    let mut fresh = 0;
    for s in c.xs.chunks_exact(2) {
        let (rows, cols, x) = (g.rows(), g.cols(), s[1] as usize);
        let line = |n: usize| -> Vec<u64> { (0..if n == 0 { x + 1 } else { n } as u64).map(|i| fresh + i).collect() };
        let mut taken = None;
        match s[0] {
            0 => g.push_row(line(cols)),
            1 => g.push_col(line(rows)),
            2 => g.insert_row(x % (rows + 1), line(cols)),
            3 => g.insert_col(x % (cols + 1), line(rows)),
            4 => taken = g.pop_row(),
            5 => taken = g.pop_col(),
            6 => taken = g.remove_row(x),
            7 => taken = g.remove_col(x),
            8 => g.transpose(),
            9 => g.flip_rows(),
            10 => g.flip_cols(),
            11 => g.rotate_left(),
            12 => g.rotate_right(),
            13 => g.rotate_half(),
            _ => if rows > 0 { g.swap((x % rows, 0), (rows - 1, x % cols)) },
        }
        fresh += 10;
        if let Some(v) = taken { out += &row(v) }
        out += &row([g.rows() as u64, g.cols() as u64, seen(g.get(1, x)), seen(g.get(x, 1))]);
        out += &list(g.iter_rows().flatten());
        if x < g.cols() { out += &list(g.iter_col(x)) }
        if x < g.rows() { out += &list(g.iter_row(x)) }
    }
    out
}

fn trees(c: &Case) -> String {
    use ego_tree::{iter::Edge, NodeId, Tree};
    fn show(t: &Tree<u64>, n: NodeId) -> String {
        let shown = t.get(n).unwrap().traverse().map(|e| match e { Edge::Open(n) => format!("{}(", n.value()), Edge::Close(_) => ")".into() });
        shown.chain([";".to_string()]).collect()
    }
    let mut out = String::new();
    let mut t = Tree::new(0);
    let mut all = vec![t.root().id()];
    for s in c.xs.chunks_exact(3) {
        let (a, b, x) = (all[s[1] as usize % all.len()], all[s[2] as usize % all.len()], all.len() as u64);
        // 自分の下へ移すと crate では輪ができ、親のない節の隣では panic するので、先に見て断る。
        let within = |t: &Tree<u64>, n: NodeId, top: NodeId| n == top || t.get(n).unwrap().ancestors().any(|p| p.id() == top);
        let placed = |t: &Tree<u64>, n: NodeId| t.get(n).unwrap().parent().is_some();
        let mut ok = true;
        match s[0] {
            0 | 1 => all.push(t.get_mut(a).unwrap().append(x).id()),
            2 => all.push(t.get_mut(a).unwrap().prepend(x).id()),
            3 | 4 => {
                ok = placed(&t, a);
                if ok { let mut n = t.get_mut(a).unwrap(); all.push(if s[0] == 3 { n.insert_before(x).id() } else { n.insert_after(x).id() }) }
            }
            5 => t.get_mut(a).unwrap().detach(),
            6 | 7 | 10 => {
                ok = if s[0] == 10 { !within(&t, a, b) } else { !within(&t, b, a) };
                if ok {
                    match s[0] {
                        6 => { t.get_mut(b).unwrap().append_id(a); }
                        7 => { t.get_mut(b).unwrap().prepend_id(a); }
                        _ => t.get_mut(a).unwrap().reparent_from_id_append(b),
                    }
                }
            }
            8 | 9 => {
                ok = placed(&t, b) && !within(&t, b, a);
                if ok { let mut n = t.get_mut(b).unwrap(); if s[0] == 8 { n.insert_id_before(a); } else { n.insert_id_after(a); } }
            }
            11 => t.get_mut(a).unwrap().sort_by(|p, q| (p.value() % 4).cmp(&(q.value() % 4))),
            _ => if x < 40 {
                all.push(t.get_mut(a).unwrap().clone_subtree().id());
                while all.len() < t.values().count() { all.push(all[0]) }
            },
        }
        out += &row([ok as u64, t.values().count() as u64, within(&t, b, a) as u64]);
        out += &list(t.get(b).unwrap().ancestors().map(|n| n.value()));
        out += &show(&t, t.root().id());
        out += &show(&t, a);
    }
    out
}

fn heaps(c: &Case) -> String {
    let mut out = String::new();
    let mut h: min_max_heap::MinMaxHeap<u64> = c.ys.iter().copied().collect();
    for s in c.xs.chunks_exact(2) {
        let x = s[1];
        let result = match s[0] {
            0 | 1 => { h.push(x); 0 }
            2 => maybe(h.pop_min()),
            3 => maybe(h.pop_max()),
            4 => maybe(h.replace_min(x)),
            5 => maybe(h.replace_max(x)),
            6 => h.push_pop_min(x),
            _ => h.push_pop_max(x),
        };
        out += &row([result, h.len() as u64, seen(h.peek_min()), seen(h.peek_max())]);
    }
    out + &row(h.into_vec_asc())
}

fn intervals(c: &Case) -> String {
    use intervaltree::{Element, IntervalTree};
    let mut out = String::new();
    let mut all: Vec<Element<u64, u64>> = c.ys.chunks_exact(2).enumerate().map(|(i, r)| (r[0]..r[1], i as u64).into()).collect();
    let (n, mut added) = (all.len() as u64, 0);
    for s in c.xs.chunks_exact(3) {
        let (from, to) = (s[1], s[2]);
        match s[0] {
            0 | 1 => { all.push((from..to, n + added).into()); added += 1 }
            2 if added > 0 => {
                let at = all.iter().position(|e| e.value == n + from % added);
                out += &row([maybe(at.map(|i| all.remove(i).value))]);
            }
            _ => {}
        }
        // crate の木は作り直せないので、操作のたびに全体から作る。
        let t: IntervalTree<u64, u64> = all.iter().cloned().collect();
        let sorted = |it: intervaltree::QueryIter<u64, u64>| { let mut v: Vec<_> = it.map(|e| (e.range.start, e.value, e.range.end)).collect(); v.sort(); v };
        let shown = |v: &[(u64, u64, u64)]| v.iter().map(|(a, v, b)| format!("{a}-{b}={v} ")).collect::<String>();
        let found = sorted(t.query(from..to));
        out += &row(found.iter().map(|e| e.0));
        out += &shown(&found);
        out += &shown(&sorted(t.query_point(from)));
        out += &row([all.len() as u64, !found.is_empty() as u64, found.len() as u64]);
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

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "litemap" => litemaps(c),
        "ring_buffer" => rings(c),
        "linked_list" => lists(c),
        "ordered_multimap" => multimaps(c),
        "hashbag" => hashbags(c),
        "grid" => grids(c),
        "arena_tree" => trees(c),
        "min_max_heap" => heaps(c),
        "interval_tree" => intervals(c),
        "segment_tree" => segments::segments(c),
        "ranked_set" => ranked(c),
        _ => return None,
    })
}
