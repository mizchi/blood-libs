//! bench/structures.blood と対になる。
use crate::*;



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
    use sucds::{bit_vectors::{prelude::*, Rank9Sel}, char_sequences::WaveletMatrix, int_vectors::CompactVector, mii_sequences::EliasFanoBuilder};
    vec![
        bench("linked_list.move", "dlv-list", "Move each of 5,000 items after another, remove half, walk", Input::nums(numbers(5000, 5000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut l = dlv_list::VecList::new();
                let all: Vec<_> = (0..i.xs.len() as u64).map(|x| l.push_back(x)).collect();
                for (k, x) in i.xs.iter().enumerate() { if k as u64 != *x { l.move_after(all[k], all[*x as usize]) } }
                for h in all.iter().step_by(2) { l.remove(*h); }
                l.iter().fold(0, |s, x| mix(s, *x))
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
    ]
}
