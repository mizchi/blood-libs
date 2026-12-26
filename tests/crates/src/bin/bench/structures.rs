//! bench/structures.blood と対になる。
use crate::*;

/// 並べ直した、重ならない語。
fn terms(count: usize) -> Vec<String> {
    let mut dice = Dice::new(41);
    let all: std::collections::BTreeSet<String> = (0..count).map(|_| (0..1 + dice.below(3)).map(|_| dice.pick(&WORDS[20..])).collect::<Vec<_>>().join("-")).collect();
    all.into_iter().collect()
}

/// 別々の数。
fn distinct(count: usize) -> Vec<u64> {
    let mut dice = Dice::new(42);
    let mut all: Vec<u64> = (0..count).map(|_| dice.next()).collect();
    all.sort();
    all.dedup();
    all.sort_by_key(|x| x.wrapping_mul(0x9E37_79B9_7F4A_7C15));
    all
}

fn climbing(count: usize) -> Vec<u64> {
    let mut dice = Dice::new(43);
    (0..count).scan(0, |at, _| { *at += dice.below(1000) as u64; Some(*at) }).collect()
}

mod sums {
    use ac_library::{MapMonoid, Monoid};
    /// 合計・最小・最大・個数
    pub struct Joined;
    impl Monoid for Joined {
        type S = (i64, i64, i64, i64);
        fn identity() -> Self::S { (0, i64::MAX, i64::MIN, 0) }
        fn binary_operation(a: &Self::S, b: &Self::S) -> Self::S { (a.0 + b.0, a.1.min(b.1), a.2.max(b.2), a.3 + b.3) }
    }
    pub struct Assign;
    impl MapMonoid for Assign {
        type M = Joined;
        type F = Option<i64>;
        fn identity_map() -> Option<i64> { None }
        fn mapping(f: &Option<i64>, x: &(i64, i64, i64, i64)) -> (i64, i64, i64, i64) { match f { Some(f) if x.3 > 0 => (f * x.3, *f, *f, x.3), _ => *x } }
        fn composition(f: &Option<i64>, g: &Option<i64>) -> Option<i64> { f.or(*g) }
    }
}

pub fn all() -> Vec<Bench> {
    use fst::{automaton::Levenshtein, IntoStreamer, Streamer};
    use sucds::{bit_vectors::{prelude::*, Rank9Sel}, char_sequences::WaveletMatrix, int_vectors::CompactVector, mii_sequences::EliasFanoBuilder};
    use xorf::Filter;
    vec![
        bench("litemap.insert", "litemap", "Insert 2,000 random keys, look each up", Input::nums(numbers(2000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut m = litemap::LiteMap::<u64, u64>::new();
                i.xs.iter().enumerate().for_each(|(k, x)| { m.insert(*x, k as u64); });
                i.xs.iter().fold(0, |s, x| mix(s, *m.get(x).unwrap()))
            }))
        }),
        bench("litemap.get", "litemap", "Build from 1,000 entries, look up 5,000 keys", Input::nums(climbing(6000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let m: litemap::LiteMap<u64, u64> = i.xs.iter().step_by(6).map(|x| (*x, x / 3)).collect();
                (0..5000).fold(0, |s, k| mix(s, m.get(&i.xs[k * 4099 % 6000]).copied().unwrap_or(1)))
            }))
        }),
        bench("ring_buffer.push_pop", "arraydeque", "Overwrite the oldest of 1,024 items, take from both ends", Input::nums(numbers(5000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut r = arraydeque::ArrayDeque::<u64, 1024, arraydeque::Wrapping>::new();
                let mut s = 0;
                for x in &i.xs { s = mix(s, r.push_back(*x).unwrap_or(1)) }
                while let Some(x) = r.pop_front() { s = mix(mix(s, x), r.pop_back().unwrap_or(1)) }
                s
            }))
        }),
        bench("linked_list.move", "dlv-list", "Move each of 5,000 items after another, remove half, walk", Input::nums(numbers(5000, 5000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut l = dlv_list::VecList::new();
                let all: Vec<_> = (0..i.xs.len() as u64).map(|x| l.push_back(x)).collect();
                for (k, x) in i.xs.iter().enumerate() { if k as u64 != *x { l.move_after(all[k], all[*x as usize]) } }
                for h in all.iter().step_by(2) { l.remove(*h); }
                l.iter().fold(0, |s, x| mix(s, *x))
            }))
        }),
        bench("ordered_multimap.append", "ordered-multimap", "Append 5,000 values under 1,000 keys, read and remove them", Input::nums(numbers(5000, 1000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut m = ordered_multimap::ListOrderedMultimap::new();
                i.xs.iter().enumerate().for_each(|(k, x)| { m.append(*x, k as u64); });
                let s = (0..1000).fold(0, |s, k| m.get_all(&k).fold(s, |s, x| mix(s, *x)));
                (0..500).for_each(|k| { m.remove_all(&k); });
                m.iter().fold(s, |s, (k, x)| mix(mix(s, *k), *x))
            }))
        }),
        bench("hashbag.count", "hashbag", "Count the words of a text of 100 KB", Input::text(prose(100_000)), |i, t, out| {
            let words: Vec<String> = i.s.split(' ').map(String::from).collect();
            out.num(t.time(&words, |words| {
                let bag: hashbag::HashBag<&str> = words.iter().map(|w| w.as_str()).collect();
                words.iter().fold(0, |s, w| mix(s, bag.contains(w.as_str()) as u64))
            }))
        }),
        bench("grid.turn", "grid", "Turn 200 × 200 cells, then add a row and a column", Input::nums(numbers(40000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut g = grid::Grid::from_vec(i.xs.clone(), 200);
                g.rotate_left();
                g.flip_rows();
                g.push_row(i.xs[..200].to_vec());
                g.insert_col(100, i.xs[..201].to_vec());
                // iter は中の並びの順で、向きを変えると行の順ではなくなる。
                g.iter_rows().flatten().fold(0, |s, x| mix(s, *x))
            }))
        }),
        bench("arena_tree.build", "ego-tree", "Add 5,000 nodes, move 1,000 of them, walk the tree", Input::nums(numbers(6000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut tree = ego_tree::Tree::new(0u64);
                let mut all = vec![tree.root().id()];
                for x in &i.xs[..5000] { let at = all[*x as usize % all.len()]; let new = tree.get_mut(at).unwrap().append(*x).id(); all.push(new) }
                for (k, x) in i.xs[5000..].iter().enumerate() {
                    // 後から加えた節は、先に加えた節の上には来ない。
                    let (n, to) = (all[4000 + k], all[*x as usize % (4000 + k)]);
                    tree.get_mut(to).unwrap().append_id(n);
                }
                tree.root().descendants().fold(0, |s, n| mix(s, *n.value()))
            }))
        }),
        bench("min_max_heap.push_pop", "min-max-heap", "Push 5,000 items, pop them from both ends", Input::nums(numbers(5000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut h = min_max_heap::MinMaxHeap::new();
                i.xs.iter().for_each(|x| h.push(*x));
                let mut s = 0;
                while let Some(x) = h.pop_min() { s = mix(mix(s, x), h.pop_max().unwrap_or(1)) }
                s
            }))
        }),
        bench("interval_tree.query", "intervaltree", "Build from 5,000 ranges, find what overlaps 2,000 others", Input::nums(numbers(10000, 1 << 20)), |i, t, out| {
            out.num(t.time(i, |i| {
                let tree: intervaltree::IntervalTree<u64, u64> = i.xs.chunks(2).enumerate().map(|(k, p)| (p[0]..p[0] + 1 + p[1] % 2000, k as u64)).collect();
                // 見つかる順は決まっていないので、足し合わせる。
                i.xs[..2000].iter().fold(0, |s, x| mix(s, tree.query(*x..*x + 500).fold(0, |s, e| s + e.value)))
            }))
        }),
        bench("segment_tree.lazy", "ac-library-rs", "2,000 changes and queries of ranges of 4,096 numbers", Input::nums(numbers(6000, 4096)), |i, t, out| {
            out.num(t.time(i, |i| {
                let start: Vec<_> = i.xs[..4096].iter().map(|x| (*x as i64, *x as i64, *x as i64, 1)).collect();
                let mut tree: ac_library::LazySegtree<sums::Assign> = start.into();
                i.xs.chunks(3).fold(0, |s, q| {
                    let (a, b) = (q[0].min(q[1]) as usize, q[0].max(q[1]) as usize);
                    tree.apply_range(a..b, Some(q[2] as i64));
                    let all = tree.prod(b / 2..b);
                    mix(mix(mix(s, all.0 as u64), all.1 as u64), all.2 as u64)
                })
            }))
        }),
        bench("segment_tree.join", "ac-library-rs", "Set 5,000 of 4,096 numbers, ask for the least of a range each time", Input::nums(numbers(5000, 4096)), |i, t, out| {
            out.num(t.time(i, |i| {
                let start: Vec<i64> = i.xs[..4096].iter().map(|x| *x as i64).collect();
                let mut tree: ac_library::Segtree<ac_library::Min<i64>> = start.into();
                i.xs.iter().enumerate().fold(0, |s, (k, x)| { tree.set(*x as usize, k as i64); mix(s, tree.prod(*x as usize / 2..*x as usize + 1) as u64) })
            }))
        }),
        bench("segment_tree.fenwick", "ac-library-rs", "Add to 5,000 of 4,096 numbers, sum a prefix each time", Input::nums(numbers(5000, 4096)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut w = ac_library::FenwickTree::new(4096, 0u64);
                i.xs.iter().fold(0, |s, x| { w.add(*x as usize, *x); mix(s, w.accum(*x as usize / 2)) })
            }))
        }),
        bench("ranked_set.insert", "skiplist", "Insert 5,000 items, find each by value and by position", Input::nums(numbers(5000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut r = skiplist::SkipSet::<u64>::new();
                i.xs.iter().for_each(|x| { r.insert(*x); });
                let n = r.len();
                i.xs.iter().fold(0, |s, x| mix(mix(s, r.rank(x).unwrap() as u64), *r.get_by_index(*x as usize % n).unwrap()))
            }))
        }),
        bench("persistent.map", "rpds", "Insert 5,000 entries keeping every version, read them from the last", Input::nums(numbers(5000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut made = vec![rpds::HashTrieMap::<u64, u64>::new()];
                i.xs.iter().enumerate().for_each(|(k, x)| made.push(made[k].insert(*x, k as u64)));
                let last = made.last().unwrap();
                i.xs.iter().fold(made[2500].size() as u64, |s, x| mix(s, *last.get(x).unwrap()))
            }))
        }),
        bench("persistent.sorted", "rpds", "Insert 5,000 entries in order of keys, keeping every version", Input::nums(numbers(5000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut made = vec![rpds::RedBlackTreeMap::<u64, u64>::new()];
                i.xs.iter().enumerate().for_each(|(k, x)| made.push(made[k].insert(*x, k as u64)));
                let last = made.last().unwrap();
                let s = i.xs.iter().fold(made[2500].size() as u64, |s, x| mix(s, *last.get(x).unwrap()));
                last.iter().fold(s, |s, (k, _)| mix(s, *k))
            }))
        }),
        bench("persistent.vector", "rpds", "Push 5,000 items and change each, keeping every version", Input::nums(numbers(5000, 5000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut made = vec![rpds::Vector::<u64>::new()];
                i.xs.iter().enumerate().for_each(|(k, x)| made.push(made[k].push_back(*x)));
                i.xs.iter().enumerate().for_each(|(k, x)| made.push(made[5000 + k].set(*x as usize, k as u64).unwrap()));
                made.last().unwrap().iter().fold(0, |s, x| mix(s, *x))
            }))
        }),
        bench("suffix_array.sort", "divsufsort", "Sort the suffixes of a text of 100 KB", Input::text(prose(100_000)), |i, t, out| {
            t.time(i, |i| divsufsort::sort(i.s.as_bytes()).into_parts().1).iter().step_by(100).for_each(|x| out.num(*x as u64))
        }),
        bench("double_array.build", "yada", "Build from 5,000 words", Input::texts(terms(5000)), |i, t, out| {
            let words: Vec<(&str, u32)> = i.ss.iter().map(|w| w.as_str()).zip(0..).collect();
            out.num(t.time(&words, |words| yada::builder::DoubleArrayBuilder::build(words).unwrap()).len() as u64)
        }),
        bench("double_array.get", "yada", "Look up 5,000 words and their prefixes", Input::texts(terms(5000)), |i, t, out| {
            let words: Vec<(&str, u32)> = i.ss.iter().map(|w| w.as_str()).zip(0..).collect();
            let d = yada::DoubleArray::new(yada::builder::DoubleArrayBuilder::build(&words).unwrap()).unwrap();
            out.num(t.time(&(d, i), |(d, i)| i.ss.iter().fold(0, |s, w| {
                let s = mix(s, d.exact_match_search(w).unwrap() as u64);
                d.common_prefix_search(w.as_str()).fold(s, |s, (x, n)| mix(s, x as u64 + n as u64))
            })))
        }),
        bench("xor_filter.xor", "xorf", "Build from 10,000 keys, then ask for 10,000", Input::nums(distinct(10000)), |i, t, out| {
            out.num(t.time(i, |i| { let f = xorf::Xor8::from(&i.xs); i.xs.iter().filter(|x| f.contains(&(**x ^ 1))).count() as u64 }))
        }),
        bench("xor_filter.fuse", "xorf", "Build from 10,000 keys, then ask for 10,000", Input::nums(distinct(10000)), |i, t, out| {
            out.num(t.time(i, |i| { let f = xorf::BinaryFuse8::try_from(&i.xs).unwrap(); i.xs.iter().filter(|x| f.contains(&(**x ^ 1))).count() as u64 }))
        }),
        bench("succinct.rank_select", "sucds", "10,000 ranks and selects in 256 K bits", Input::nums(numbers(10000, 100_000)), |i, t, out| {
            let b = Rank9Sel::from_bits((0..1u64 << 18).map(|k| k.wrapping_mul(0x9E37_79B9_7F4A_7C15) >> 62 != 0)).select1_hints();
            out.num(t.time(&(b, i), |(b, i)| i.xs.iter().fold(0, |s, x| mix(mix(s, b.rank1(*x as usize).unwrap() as u64), b.select1(*x as usize).unwrap() as u64))))
        }),
        bench("succinct.elias_fano", "sucds", "Pack 10,000 rising numbers, read them, find 5,000 others", Input::nums(climbing(10000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut b = EliasFanoBuilder::new(i.xs[9999] + 1, 10000).unwrap();
                b.extend(i.xs.iter().copied()).unwrap();
                let e = b.build().enable_rank();
                let s = e.iter(0).fold(0, mix);
                i.xs[..5000].iter().fold(s, |s, x| mix(mix(s, e.select(*x as usize % 10000).unwrap()), e.rank(*x + 1000).unwrap() as u64))
            }))
        }),
        bench("succinct.wavelet", "sucds", "Ranks, selects and medians in 10,000 numbers", Input::nums(numbers(10000, 1000)), |i, t, out| {
            let w = WaveletMatrix::new(CompactVector::from_slice(&i.xs), Rank9Sel::new).unwrap();
            out.num(t.time(&(w, i), |(w, i)| i.xs[..2000].iter().enumerate().fold(0, |s, (k, x)| {
                let s = mix(mix(s, w.rank(5 * k, *x).unwrap() as u64), w.select(0, *x).unwrap() as u64);
                mix(s, w.quantile(k..k + 101, 50).unwrap())
            })))
        }),
        bench("fst.build", "fst", "Build from 5,000 words", Input::texts(terms(5000)), |i, t, out| {
            out.bytes(t.time(i, |i| fst::Map::from_iter(i.ss.iter().zip(0..)).unwrap()).as_fst().as_bytes())
        }),
        bench("fst.get", "fst", "Look up 5,000 words, then go through all", Input::texts(terms(5000)), |i, t, out| {
            let m = fst::Map::from_iter(i.ss.iter().zip(0..)).unwrap();
            out.num(t.time(&(m, i), |(m, i)| {
                let s = i.ss.iter().fold(0, |s, w| mix(s, m.get(w).unwrap()));
                let (mut all, mut s) = (m.stream(), s);
                while let Some((w, x)) = all.next() { s = mix(s, x + w.len() as u64) }
                s
            }))
        }),
        bench("fst.near", "fst", "Words within 2 letters of another, among 5,000", Input::texts(terms(5000)), |i, t, out| {
            let m = fst::Map::from_iter(i.ss.iter().zip(0..)).unwrap();
            let near = Levenshtein::new("parser-stream", 2).unwrap();
            out.num(t.time(&(m, near), |(m, near)| {
                let (mut all, mut s) = (m.search(near).into_stream(), 0);
                while let Some((_, x)) = all.next() { s = mix(s, x) }
                s
            }))
        }),
        bench("fst.union", "fst", "Join three maps of 2,500 words", Input::texts(terms(5000)), |i, t, out| {
            let maps: Vec<_> = (0..3).map(|k| fst::Map::from_iter(i.ss.iter().zip(0..).filter(|(_, x)| (x + k) % 4 < 2)).unwrap()).collect();
            out.num(t.time(&maps, |maps| {
                let (mut all, mut s) = (maps.iter().fold(fst::map::OpBuilder::new(), |b, m| b.add(m)).union(), 0);
                while let Some((w, found)) = all.next() { s = mix(s, found.iter().map(|x| x.value).sum::<u64>() + w.len() as u64) }
                s
            }))
        }),
    ]
}
