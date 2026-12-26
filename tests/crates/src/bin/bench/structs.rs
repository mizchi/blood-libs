//! bench/structs.blood と対になる。データ構造は、手順を乱数で作り、途中の答えと最後の中身をすべて比べる。
use crate::*;

/// 1 つの数を手順の種類とキーと値に分ける。
struct Step { op: u64, key: u64, value: u64 }
fn step(i: &Input, x: u64) -> Step { Step { op: x & 255, key: (x >> 8 & 0xffff) % i.n, value: x >> 24 & 0xffff } }

/// `k` 個までの手順。キーの種類が少ないと、同じキーがよく重なる。
fn steps(dice: &mut Dice, k: usize) -> Input {
    let count = dice.below(k + 2);
    Input::nums((0..count).map(|_| dice.next() >> 8).collect()).n(1 + dice.below(40) as u64)
}
fn steps_and_bytes(dice: &mut Dice, k: usize) -> Input {
    let b = (0..dice.below(24)).map(|_| dice.next() as u8).collect();
    Input { b, ..steps(dice, k) }
}

impl Out {
    fn flag(&mut self, x: bool) { self.num(x.into()) }
    fn maybe(&mut self, x: Option<u64>) { match x { Some(x) => self.num(x), None => self.text("-") } }
}

type Spans = sif_itree::ITree<u64, u64>;
fn spans(i: &Input) -> Spans { i.xs.iter().zip(0..).map(|(x, k)| (*x..x + k % 90, k)).collect() }
/// 各節点の親を、すでにある節点から選ぶ。
fn grown(i: &Input) -> ego_tree::Tree<u64> {
    let mut t = ego_tree::Tree::with_capacity(0, i.xs.len() + 1);
    let mut ids = vec![t.root().id()];
    for &x in &i.xs { ids.push(t.get_mut(ids[x as usize % ids.len()]).unwrap().append(x).id()) }
    t
}
fn mapped(i: &Input) -> ordered_multimap::ListOrderedMultimap<u64, u64> {
    let mut m = ordered_multimap::ListOrderedMultimap::new();
    for (&x, k) in i.xs.iter().zip(0..) { m.append(x, k); }
    m
}

pub fn all() -> Vec<Bench> {
    vec![
        bench("litemap.build", "litemap", "Collect 5,000 pairs in any order", Input::nums(numbers(5000, 100000)), |i, t, out| {
            let m: litemap::LiteMap<u64, u64> = t.time(i, |i| i.xs.iter().map(|&x| (x, x + 1)).collect());
            m.iter().for_each(|(k, v)| out.num(k ^ v << 20))
        }),
        bench("litemap.insert", "litemap", "Insert 1,000 pairs one by one", Input::nums(numbers(1000, 100000)), |i, t, out| {
            let m = t.time(i, |i| { let mut m = litemap::LiteMap::<u64, u64>::new_vec(); for &x in &i.xs { m.insert(x, x + 1); } m });
            m.iter().for_each(|(k, v)| out.num(k ^ v << 20))
        }),
        bench("litemap.get", "litemap", "Look up 5,000 keys in a map of 5,000", Input::nums(numbers(5000, 10000)), |i, t, out| {
            let m: litemap::LiteMap<u64, u64> = i.xs.iter().map(|&x| (x, x + 1)).collect();
            out.num(t.time(&(m, i), |(m, i)| i.xs.iter().map(|x| m.get(&(x ^ 1)).copied().unwrap_or(7)).fold(0, mix)))
        }),
        bench("bit_vec.push", "bit-vec", "Push 20,000 bits and set 5,000", Input::nums(numbers(5000, 20000)), |i, t, out| {
            let v = t.time(i, |i| {
                let mut v = bit_vec::BitVec::new();
                for k in 0..20000 { v.push(k % 3 == 1) }
                for &x in &i.xs { v.set(x as usize, x % 2 == 0) }
                v
            });
            out.bytes(&v.to_bytes())
        }),
        bench("bit_vec.logic", "bit-vec", "Or, and, xor and count of 100,000 bits", Input::bytes(noise(25000)), |i, t, out| {
            let two = (bit_vec::BitVec::from_bytes(&i.b[..12500]), bit_vec::BitVec::from_bytes(&i.b[12500..]));
            let v = t.time(&two, |(a, b)| { let mut v = a.clone(); v.or(b); v.xor(a); v.and(b); let n = v.count_ones(); (v, n) });
            out.num(v.1);
            out.bytes(&v.0.to_bytes())
        }),
        bench("bit_vec.read", "bit-vec", "Read 100,000 bits one by one", Input::bytes(noise(12500)), |i, t, out| {
            out.num(t.time(&bit_vec::BitVec::from_bytes(&i.b), |v| v.iter().zip(0..).fold(0u64, |sum, (bit, k)| sum ^ if bit { k } else { 0 })))
        }),
        bench("arraydeque.queue", "arraydeque", "10,000 pushes and pops at both ends", Input::nums(numbers(10000, 100000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut d = arraydeque::ArrayDeque::<u64, 256, arraydeque::Wrapping>::new();
                let mut sum = 0;
                for &x in &i.xs {
                    match x % 5 {
                        0 | 1 => { d.push_back(x); }
                        2 => { d.push_front(x); }
                        3 => sum = mix(sum, d.pop_front().unwrap_or(1)),
                        _ => sum = mix(sum, d.pop_back().unwrap_or(2)),
                    }
                }
                sum
            }))
        }),
        bench("ordered_multimap.build", "ordered-multimap", "Append 5,000 values under 1,000 keys", Input::nums(numbers(5000, 1000)), |i, t, out| {
            t.time(i, mapped).iter().for_each(|(k, v)| out.num(k ^ v << 20))
        }),
        bench("ordered_multimap.read", "ordered-multimap", "All values of 1,000 keys, then of the whole map", Input::nums(numbers(5000, 1000)), |i, t, out| {
            out.num(t.time(&mapped(i), |m| (0..1000).flat_map(|k| m.get_all(&k)).chain(m.values()).copied().fold(0, mix)))
        }),
        bench("ordered_multimap.remove", "ordered-multimap", "Build, then remove 500 keys", Input::nums(numbers(5000, 1000)), |i, t, out| {
            let m = t.time(i, |i| { let mut m = mapped(i); for k in 0..500 { m.remove_all(&(k * 2)).for_each(|_| ()) } m });
            m.iter().for_each(|(k, v)| out.num(k ^ v << 20))
        }),
        bench("hashbag.count", "hashbag", "Count 10,000 numbers of 1,000 kinds", Input::nums(numbers(10000, 1000)), |i, t, out| {
            let bag: hashbag::HashBag<u64> = t.time(i, |i| i.xs.iter().copied().collect());
            (0..1000).for_each(|k| out.num(bag.contains(&k) as u64))
        }),
        bench("hashbag.difference", "hashbag", "What one bag of 5,000 has more than another", Input::nums(numbers(10000, 2000)), |i, t, out| {
            let two: (hashbag::HashBag<u64>, hashbag::HashBag<u64>) = (i.xs[..5000].iter().copied().collect(), i.xs[5000..].iter().copied().collect());
            let bag: hashbag::HashBag<u64> = t.time(&two, |(a, b)| { let mut more = hashbag::HashBag::new(); a.difference(b).for_each(|(x, n)| { more.insert_many(*x, n); }); more });
            (0..2000).for_each(|k| out.num(bag.contains(&k) as u64))
        }),
        bench("min_max_heap.push_pop", "min-max-heap", "Push 5,000 and pop from both ends", Input::nums(numbers(5000, 100000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut h = min_max_heap::MinMaxHeap::new();
                i.xs.iter().for_each(|&x| h.push(x));
                let mut sum = 0;
                while let Some(a) = h.pop_min() { sum = mix(mix(sum, a), h.pop_max().unwrap_or(0)) }
                sum
            }))
        }),
        bench("min_max_heap.build", "min-max-heap", "Heap order for 10,000 numbers", Input::nums(numbers(10000, 100000)), |i, t, out| {
            out.nums(t.time(i, |i| min_max_heap::MinMaxHeap::from(i.xs.clone())).iter().copied())
        }),
        bench("interval_tree.build", "sif-itree", "Build a tree of 5,000 intervals", Input::nums(numbers(5000, 100000)), |i, t, out| {
            t.time(i, spans).iter().for_each(|x| out.num(x.0.start))
        }),
        bench("interval_tree.query", "sif-itree", "2,000 queries of 5,000 intervals", Input::nums(numbers(5000, 100000)), |i, t, out| {
            out.num(t.time(&(spans(i), i), |(tree, i)| {
                let mut sum = 0u64;
                for &x in &i.xs[..2000] {
                    let _: std::ops::ControlFlow<()> = tree.query(x + 5..x + 60, |found| { sum += found.1; std::ops::ControlFlow::Continue(()) });
                }
                sum
            }))
        }),
        bench("grid.turn", "grid", "Turn a grid of 100 by 80 and flip it", Input::nums(numbers(8000, 100000)), |i, t, out| {
            let g = t.time(i, |i| { let mut g = grid::Grid::from_vec(i.xs.clone(), 80); g.rotate_left(); g.flip_cols(); g.rotate_right(); g });
            out.nums(g.iter_rows().flatten().copied())
        }),
        bench("grid.insert", "grid", "Insert 20 columns and 20 rows, take 20 away", Input::nums(numbers(5000, 100000)), |i, t, out| {
            let g = t.time(i, |i| {
                let mut g = grid::Grid::from_vec(i.xs.clone(), 50);
                for k in 0..20 { g.insert_col(k * 2, i.xs[k..k + 100].to_vec()) }
                for k in 0..20 { g.insert_row(k * 3, i.xs[k..k + 70].to_vec()) }
                for k in 0..10 { g.remove_col(k * 5); g.remove_row(k * 7); }
                g
            });
            out.nums(g.iter_rows().flatten().copied())
        }),
        bench("ego_tree.build", "ego-tree", "Append 5,000 nodes to parents all over the tree", Input::nums(numbers(5000, 100000)), |i, t, out| {
            out.nums(t.time(i, grown).root().descendants().map(|n| *n.value()))
        }),
        bench("ego_tree.walk", "ego-tree", "Visit 5,000 nodes in order", Input::nums(numbers(5000, 100000)), |i, t, out| {
            out.num(t.time(&grown(i), |t| t.root().descendants().map(|n| *n.value()).fold(0, mix)))
        }),
        bench("ego_tree.move", "ego-tree", "Move 5,000 nodes under the root", Input::nums(numbers(5000, 100000)), |i, t, out| {
            let t = t.time(&grown(i), |t| {
                let mut t = t.clone();
                let ids: Vec<_> = t.nodes().skip(1).map(|n| n.id()).collect();
                let mut root = t.root_mut();
                for id in ids { root.prepend_id(id); }
                t
            });
            out.nums(t.root().children().map(|n| *n.value()))
        }),
        bench("permutation.sort", "permutation", "The order that sorts 5,000 numbers", Input::nums(numbers(5000, 100000)), |i, t, out| {
            let p = t.time(i, |i| permutation::sort(&i.xs));
            out.nums(p.apply_slice((0..5000).collect::<Vec<u64>>()))
        }),
        bench("permutation.apply", "permutation", "Move 5,000 numbers to an order and back", Input::nums(numbers(5000, 100000)), |i, t, out| {
            out.nums(t.time(&(permutation::sort(&i.xs), i.xs.clone()), |(p, xs)| {
                let (mut p, mut xs) = (p.clone(), xs.clone());
                p.apply_slice_in_place(&mut xs);
                xs[7] = 1;
                p.apply_inv_slice_in_place(&mut xs);
                xs
            }))
        }),
    ]
}

pub fn checks() -> Vec<Check> {
    vec![
        check("litemap.check", steps, |i, o| {
            let mut m = litemap::LiteMap::<u64, u64>::new_vec();
            let mut kept = Vec::new();
            for &x in &i.xs {
                let s = step(i, x);
                match s.op % 8 {
                    0 | 1 => o.maybe(m.insert(s.key, s.value)),
                    2 => { m.remove(&s.key); o.num(m.len() as u64) }
                    3 => o.flag(m.try_append(s.key, s.value).is_none()),
                    4 => o.flag(m.try_insert(s.key, s.value).is_none()),
                    5 => {
                        o.maybe(m.get(&s.key).copied());
                        o.num(m.find_index(&s.key).map_or_else(|at| at + 1000, |at| at) as u64)
                    }
                    6 => kept.push((s.key, s.value)),
                    _ => {
                        let more = std::mem::take(&mut kept);
                        match s.value % 3 {
                            0 => m.extend(more),
                            1 => if let Some(old) = m.extend_from_litemap(more.into_iter().collect()) {
                                old.iter().for_each(|(k, v)| { o.num(*k); o.num(*v) })
                            },
                            _ => m.retain(|k, v| (k + v) % 5 != 0),
                        }
                    }
                }
            }
            m.iter().for_each(|(k, v)| { o.num(*k); o.num(*v) })
        }),
        check("bit_vec.check", steps_and_bytes, |i, o| {
            let mut v = bit_vec::BitVec::from_bytes(&i.b);
            let mut w = bit_vec::BitVec::from_fn(i.n as usize * 3, |k| k % 3 == 1);
            for &x in &i.xs {
                let s = step(i, x);
                let (n, bit) = (v.len(), s.value % 2 == 1);
                match s.op % 16 {
                    0 | 1 => v.push(bit),
                    2 => o.num(v.pop().map_or(9, u64::from)),
                    3 => v.insert(s.value as usize % (n + 1), bit),
                    4 => if n > 0 { v.set(s.value as usize % n, bit); o.flag(v[s.key as usize % n]) },
                    5 => if n < 5000 { v.append(&mut w.clone()) },
                    // 0.8.0 の split_off は余分な語を残し、count_zeros の答えが増える。ビットから作り直す。
                    6 => w = v.split_off(s.value as usize % (n + 1)).iter().collect(),
                    7 => v.truncate(s.value as usize),
                    8 => v.grow(s.key as usize * 2, bit),
                    9 => v.negate(),
                    10 | 11 => {
                        w.truncate(n);
                        w.grow(n - w.len(), bit);
                        let old = v.clone();
                        match s.value / 2 % 7 {
                            0 => v.or(&w), 1 => v.and(&w), 2 => v.xor(&w), 3 => v.difference(&w), 4 => v.nor(&w), 5 => v.nand(&w), _ => v.xnor(&w),
                        };
                        // 0.8.0 の nor と xnor は、使わないビットのせいで、変わっていなくても true を返す。
                        o.flag(v != old)
                    }
                    12 => { o.num(v.count_ones()); o.num(v.count_zeros()); o.flag(v.all()); o.flag(v.none()) }
                    13 => o.text(match v.cmp(&w) { std::cmp::Ordering::Less => "<", std::cmp::Ordering::Equal => "=", _ => ">" }),
                    14 => o.bytes(&v.to_bytes()),
                    _ => if s.value % 4 == 0 { v.set_all() } else if s.value % 4 == 2 { v.clear() } else { o.flag(v == w) },
                }
            }
            o.text(&v.to_string());
            o.text(&w.to_string());
            o.num(v.iter().enumerate().filter(|(_, bit)| *bit).fold(0, |n, (k, _)| n * 31 % 1_000_003 + k as u64))
        }),
        check("arraydeque.check", steps, |i, o| {
            let mut d = arraydeque::ArrayDeque::<u64, 7, arraydeque::behavior::Saturating>::new();
            let mut r = arraydeque::ArrayDeque::<u64, 7, arraydeque::behavior::Wrapping>::new();
            for &x in &i.xs {
                let s = step(i, x);
                let at = s.key as usize;
                match s.op % 20 {
                    0..=2 => o.flag(d.push_back(s.value).is_ok()),
                    3 | 4 => o.flag(d.push_front(s.value).is_ok()),
                    5 | 6 => o.maybe(r.push_back(s.value)),
                    7 => o.maybe(r.push_front(s.value)),
                    8 => o.maybe(d.pop_front()),
                    9 => o.maybe(d.pop_back()),
                    10 => o.maybe(r.pop_back()),
                    11 => o.flag(d.insert(at % (d.len() + 1), s.value).is_ok()),
                    12 => o.maybe(d.remove(at % 8)),
                    13 => o.maybe(d.swap_remove_back(at % 8)),
                    14 => o.maybe(d.swap_remove_front(at % 8)),
                    15 => d.retain(|x| x % 3 != 0),
                    16 => {
                        let from = at % (r.len() + 1);
                        o.nums(r.drain(from..from + s.value as usize % (r.len() + 1 - from)))
                    }
                    17 => { let rest = d.split_off(at % (d.len() + 1)); o.nums(rest.iter().copied()); o.flag(rest == d) }
                    18 => { o.maybe(d.front().copied()); o.maybe(d.back().copied()); o.maybe(d.get(at % 8).copied()); o.flag(d.contains(&s.value)) }
                    _ => if s.value % 2 == 0 { d.linearize(); o.nums(d.iter().copied()) } else { o.nums(r.iter().copied()) },
                }
            }
            o.nums(d);
            o.nums(r)
        }),
        check("ordered_multimap.check", steps, |i, o| {
            let mut m = ordered_multimap::ListOrderedMultimap::<u64, u64>::new();
            for &x in &i.xs {
                let s = step(i, x);
                match s.op % 12 {
                    0..=4 => o.flag(m.append(s.key, s.value)),
                    5 => o.nums(m.insert_all(s.key, s.value)),
                    6 => o.nums(m.remove_all(&s.key)),
                    7 => if let Some((k, v)) = m.pop_front() { o.num(k.into_owned()); o.num(v) },
                    8 => if let Some((k, v)) = m.pop_back() { o.num(k.into_owned()); o.num(v) },
                    9 => { o.maybe(m.get(&s.key).copied()); o.num(m.entry_len(&s.key) as u64); o.nums(m.get_all(&s.key).copied()) }
                    10 => {
                        if let Some((k, v)) = m.front() { o.num(*k); o.num(*v) }
                        if let Some((k, v)) = m.back() { o.num(*k); o.num(*v) }
                        m.get_all_mut(&s.key).for_each(|v| *v += 1)
                    }
                    // 0.7.3 の retain は、同じキーの続いた値を消すと落ちる。先頭に印を置いてキーの順を保ち、作り直す。
                    _ => if s.value % 4 == 0 {
                        let kept: Vec<_> = m.iter().filter(|(k, v)| (*k + *v) % 3 != 0).map(|(k, v)| (*k, *v)).collect();
                        let keys: Vec<u64> = m.keys().copied().filter(|k| kept.iter().any(|x| x.0 == *k)).collect();
                        m = keys.iter().map(|k| (*k, 0)).chain(kept).collect();
                        keys.iter().for_each(|_| { m.pop_front(); })
                    } else { o.nums(m.keys().copied()) },
                }
            }
            o.num(m.values_len() as u64);
            o.num(m.keys_len() as u64);
            m.iter().for_each(|(k, v)| { o.num(*k); o.num(*v) })
        }),
        check("hashbag.check", steps, |i, o| {
            fn bag<'a>(o: &mut Out, all: impl Iterator<Item = (&'a u64, usize)>) {
                let mut all: Vec<_> = all.collect();
                all.sort();
                all.into_iter().for_each(|(x, n)| { o.num(*x); o.num(n as u64) })
            }
            let (mut a, mut b) = (hashbag::HashBag::new(), hashbag::HashBag::new());
            for &x in &i.xs {
                let s = step(i, x);
                match s.op % 9 {
                    0 | 1 => o.num(a.insert(s.key) as u64),
                    2 => o.num(b.insert_many(s.key, s.value as usize % 5) as u64),
                    3 => o.num(a.remove(&s.key) as u64),
                    4 => o.num(b.remove_up_to(&s.key, s.value as usize % 4) as u64),
                    5 => o.num(a.take_all(&s.key).map_or(0, |(_, n)| n as u64)),
                    6 => a.retain(|x, n| (*x as usize + n) % 4),
                    7 => { bag(o, a.difference(&b)); bag(o, a.not_in(&b)) }
                    _ => { o.num(a.len() as u64); o.num(a.set_len() as u64); o.flag(a == b) }
                }
            }
            bag(o, a.set_iter());
            bag(o, b.set_iter())
        }),
        check("min_max_heap.check", steps, |i, o| {
            let mut h = min_max_heap::MinMaxHeap::new();
            for &x in &i.xs {
                let s = step(i, x);
                match s.op % 12 {
                    0..=4 => h.push(s.value),
                    5 => o.maybe(h.pop_min()),
                    6 => o.maybe(h.pop_max()),
                    7 => o.maybe(h.replace_min(s.value)),
                    8 => o.maybe(h.replace_max(s.value)),
                    9 => o.num(h.push_pop_min(s.value)),
                    10 => o.num(h.push_pop_max(s.value)),
                    _ => {
                        o.maybe(h.peek_min().copied());
                        o.maybe(h.peek_max().copied());
                        if s.value % 4 == 0 { h = h.into_vec().into() }
                    }
                }
            }
            o.nums(h.iter().copied());
            o.nums(h.into_vec_asc())
        }),
        check("interval_tree.check", steps, |i, o| {
            use std::ops::ControlFlow::{self, Continue};
            let (items, asks) = i.xs.split_at(i.xs.len() / 2);
            let t: sif_itree::ITree<u64, usize> = items.iter().enumerate().map(|(k, x)| (x % 1000..x % 1000 + (x >> 16) % 80, k)).collect();
            for x in asks {
                let (x, n) = (x % 1000, (x >> 16) % 40);
                let mut hits = Vec::new();
                let _: ControlFlow<()> = t.query(x..x + n, |found| { hits.push(found.1 as u64); Continue(()) });
                hits.sort();
                o.nums(std::mem::take(&mut hits));
                let _: ControlFlow<()> = t.query(x..=x + n, |found| { hits.push(found.1 as u64); Continue(()) });
                hits.sort();
                o.nums(hits)
            }
        }),
        check("grid.check", steps, |i, o| {
            let width = 1 + i.n as usize % 5;
            let data = (0..(width as u64 * (i.n % 7))).collect::<Vec<_>>();
            let mut g = if i.n % 2 == 0 { grid::Grid::from_vec(data, width) } else {
                // 列ごとに並べるときも、crate の from_vec_with_order は列数を取る。
                let cols = data.len() / width;
                if cols == 0 { grid::Grid::new_with_order(0, 0, grid::Order::ColumnMajor) } else { grid::Grid::from_vec_with_order(data, cols, grid::Order::ColumnMajor) }
            };
            fn lane(xs: Option<Vec<u64>>, o: &mut Out) { match xs { Some(v) => o.nums(v), None => o.text("-") } }
            for &x in &i.xs {
                let s = step(i, x);
                let (rows, cols, key, value) = (g.rows(), g.cols(), s.key as usize, s.value as usize);
                let row = |_| (0..if cols == 0 { width } else { cols } as u64).map(|k| s.value + k).collect::<Vec<_>>();
                let col = |_| (0..if rows == 0 { width } else { rows } as u64).map(|k| s.value + k).collect::<Vec<_>>();
                match s.op % 20 {
                    0 => if rows < 12 { g.push_row(row(())) },
                    1 => if cols < 12 { g.push_col(col(())) },
                    2 => if rows < 12 { g.insert_row(key % (rows + 1), row(())) },
                    3 => if cols < 12 { g.insert_col(key % (cols + 1), col(())) },
                    4 => lane(g.pop_row(), o),
                    5 => lane(g.pop_col(), o),
                    6 => lane(g.remove_row(key % (rows + 1)), o),
                    7 => lane(g.remove_col(key % (cols + 1)), o),
                    8 => g.transpose(),
                    9 => g.flip_rows(),
                    10 => g.flip_cols(),
                    11 => g.rotate_left(),
                    12 => g.rotate_right(),
                    13 => g.rotate_half(),
                    14 => if rows < 12 { g.expand_rows(value % 3) },
                    15 => if cols < 12 { g.expand_cols(value % 3) },
                    16 => o.maybe(g.get(key % (rows + 2), value % (cols + 2)).copied()),
                    17 => if rows * cols > 0 { g[(key % rows, value % cols)] = s.value; g.swap((key % rows, 0), (0, value % cols)) },
                    18 => {
                        if rows * cols > 0 { o.nums(g.iter_row(key % rows).copied()); o.nums(g.iter_col(key % cols).copied()) }
                        g.indexed_iter().for_each(|((r, c), x)| { o.num((r * 100 + c) as u64); o.num(*x) })
                    }
                    _ => { let h = g.map_ref(|x| x * 2); o.flag(h == g); o.num(h.iter().sum()) }
                }
                o.num(g.rows() as u64); o.num(g.cols() as u64)
            }
            o.nums(g.iter().copied())
        }),
        check("permutation.check", steps, |i, o| {
            use permutation::Permutation;
            let xs: Vec<u64> = i.xs.iter().map(|&x| step(i, x).key).collect();
            let n = xs.len();
            let (mut p, by) = (permutation::sort(&xs), permutation::sort_by_key(&i.xs, |x| x >> 24 & 7));
            let same = permutation::sort_by(&i.xs, |a, b| (b >> 24 & 7).cmp(&(a >> 24 & 7)));
            let each = |p: &Permutation, o: &mut Out| (0..n).for_each(|k| { o.num(p.apply_inv_idx(k) as u64); o.num(p.apply_idx(k) as u64) });
            for p in [&p, &by, &same, &by.clone().inverse(), &(&p * &by), &(&by * &same.clone().inverse())] { each(p, o); o.nums(p.apply_slice(&xs)); o.nums(p.apply_inv_slice(&xs)) }
            let mut moved = i.xs.clone();
            p.apply_slice_in_place(&mut moved);
            o.nums(moved.clone());
            p.apply_inv_slice_in_place(&mut moved);
            p.apply_inv_slice_in_place(&mut moved);
            o.nums(moved);
            // 数の並びから順を作る。欠けや重なりがあるものは valid で見分ける。
            let to: Vec<usize> = xs.iter().zip(0..).map(|(&x, k)| if i.n < 20 { (k + i.n as usize) % n } else { x as usize }).collect();
            let q = Permutation::oneline(to);
            o.flag(q.valid());
            if q.valid() { each(&q, o) }
        }),
        check("ego_tree.check", steps, |i, o| {
            let mut t = ego_tree::Tree::new(0u64);
            let mut ids = vec![t.root().id()];
            for &x in &i.xs {
                let s = step(i, x);
                let (a, b) = (ids[s.key as usize % ids.len()], ids[s.value as usize % ids.len()]);
                let under = a == b || t.get(b).unwrap().ancestors().any(|n| n.id() == a);
                let hung = t.get(b).unwrap().parent().is_some();
                match s.op % 20 {
                    0 | 1 => ids.push(t.get_mut(a).unwrap().append(s.value).id()),
                    2 => ids.push(t.get_mut(a).unwrap().prepend(s.value).id()),
                    3 => if hung { ids.push(t.get_mut(b).unwrap().insert_before(s.value).id()) },
                    4 => if hung { ids.push(t.get_mut(b).unwrap().insert_after(s.value).id()) },
                    5 => ids.push(t.orphan(s.value).id()),
                    6 | 7 => if !under { t.get_mut(b).unwrap().append_id(a); },
                    8 => if !under { t.get_mut(b).unwrap().prepend_id(a); },
                    9 => if !under && hung { t.get_mut(b).unwrap().insert_id_before(a); },
                    10 => if !under && hung { t.get_mut(b).unwrap().insert_id_after(a); },
                    11 => t.get_mut(a).unwrap().detach(),
                    // 0.11.1 の reparent_from_id_* は、途中の子の親を直さない。1 つずつ動かす。
                    12 => if !under { while let Some(id) = t.get(a).unwrap().first_child().map(|n| n.id()) { t.get_mut(b).unwrap().append_id(id); } },
                    13 => if !under { while let Some(id) = t.get(a).unwrap().last_child().map(|n| n.id()) { t.get_mut(b).unwrap().prepend_id(id); } },
                    14 => {
                        let mut other = ego_tree::Tree::new(s.value);
                        other.root_mut().append(s.key).append(s.op);
                        ids.push(match s.value % 3 {
                            0 => t.get_mut(a).unwrap().append_subtree(other).id(),
                            1 => t.get_mut(a).unwrap().prepend_subtree(other).id(),
                            _ => t.extend_tree(other).id(),
                        })
                    }
                    15 => t.get_mut(a).unwrap().sort_by(|x, y| (x.value() % 16).cmp(&(y.value() % 16))),
                    16 => *t.get_mut(a).unwrap().value() += 1,
                    17 => o.nums(t.get(a).unwrap().descendants().map(|n| *n.value())),
                    18 => for edge in t.get(a).unwrap().traverse() {
                        match edge {
                            ego_tree::iter::Edge::Open(n) => o.num(*n.value()),
                            ego_tree::iter::Edge::Close(n) => { o.text(")"); o.num(*n.value()) }
                        }
                    },
                    _ => {
                        let n = t.get(a).unwrap();
                        for id in [n.parent(), n.prev_sibling(), n.next_sibling(), n.first_child(), n.last_child()] { o.maybe(id.map(|n| *n.value())) }
                        o.flag(n.has_children()); o.flag(n.has_siblings());
                        o.nums(n.children().map(|n| *n.value()))
                    }
                }
            }
            o.num(t.nodes().count() as u64);
            o.text(&t.to_string());
            ids.iter().for_each(|&id| o.maybe(t.get(id).unwrap().parent().map(|n| *n.value())))
        }),
    ]
}
