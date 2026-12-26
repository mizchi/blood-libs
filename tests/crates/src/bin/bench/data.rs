//! bench/data.blood と対になる。
use crate::*;

#[derive(Copy, Clone, Debug, PartialEq)]
struct Key(u32);
impl ena::unify::UnifyKey for Key {
    type Value = ();
    fn index(&self) -> u32 { self.0 }
    fn from_index(u: u32) -> Self { Key(u) }
    fn tag() -> &'static str { "Key" }
}

struct Words;
impl bm25::Tokenizer for Words {
    fn tokenize(&self, text: &str) -> Vec<String> { text.split(' ').map(String::from).collect() }
}

/// 25 件に 1 件だけ大きく外れる待ち時間。
fn delays(count: usize) -> Vec<u64> {
    let mut dice = Dice::new(12);
    (0..count).map(|_| (1000 + dice.below(500)) as u64 * if dice.below(25) == 0 { 40 } else { 1 }).collect()
}
fn places(count: usize) -> Vec<f64> {
    let mut dice = Dice::new(13);
    (0..count).map(|_| (dice.unit() * 4096.0).floor() / 4.0).collect()
}
fn rare_numbers(count: usize) -> Vec<u64> {
    let mut dice = Dice::new(14);
    (0..count).map(|_| dice.next() >> 8 | 1).collect()
}

pub fn all() -> Vec<Bench> {
    use rstar::primitives::GeomWithData;
    type Tree = rstar::RTree<GeomWithData<[f64; 2], u64>>;
    vec![
        bench("primes.is_prime", "primal-check", "1,000 odd numbers of 56 bits", Input::nums(rare_numbers(1000)), |i, t, out| {
            out.num(t.time(i, |i| i.xs.iter().filter(|&&x| primal_check::miller_rabin(x)).count()) as u64)
        }),
        bench("bimap.insert", "bimap", "Insert 5,000 pairs, look each up both ways", Input::nums(numbers(10000, 1 << 31)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut m = bimap::BiHashMap::new();
                i.xs.chunks(2).for_each(|p| { m.insert(p[0], p[1]); });
                i.xs.chunks(2).fold(0, |s, p| mix(mix(s, *m.get_by_left(&p[0]).unwrap()), *m.get_by_right(&p[1]).unwrap()))
            }))
        }),
        bench("priority_queue.push_pop", "priority-queue", "Push 5,000 items, raise each, pop them all", Input::nums(numbers(5000, 1 << 30)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut q = priority_queue::PriorityQueue::new();
                i.xs.iter().enumerate().for_each(|(k, &x)| { q.push(k as u64, x << 13 | k as u64); });
                i.xs.iter().enumerate().for_each(|(k, &x)| { q.change_priority(&(k as u64), (x + x / 2) << 13 | k as u64); });
                let mut s = 0;
                while let Some((key, _)) = q.pop() { s = mix(s, key) }
                s
            }))
        }),
        bench("rangemap.insert", "rangemap", "Insert 2,000 ranges, look up 2,000 keys", Input::nums(numbers(4000, 1 << 20)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut m = rangemap::RangeMap::new();
                i.xs.chunks(2).for_each(|p| m.insert(p[0]..p[0] + 1 + p[1] % 1000, p[1] % 5));
                i.xs.chunks(2).fold(m.len() as u64, |s, p| mix(s, m.get(&p[1]).copied().unwrap_or(9)))
            }))
        }),
        bench("union_find.union", "ena", "10,000 unions of 10,000 keys, then find each", Input::nums(numbers(20000, 10000)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut u = ena::unify::InPlaceUnificationTable::<Key>::new();
                (0..10000).for_each(|_| { u.new_key(()); });
                i.xs.chunks(2).for_each(|p| u.union(Key(p[0] as u32), Key(p[1] as u32)));
                (0..10000).filter(|&k| u.unioned(Key(k), Key(0))).count()
            }) as u64)
        }),
        bench("interner.intern", "string-interner", "10,000 words, 1,000 of them different", Input::texts({ let all = names(1000); numbers(10000, 1000).iter().map(|&k| all[k as usize].clone()).collect() }), |i, t, out| {
            use string_interner::{DefaultBackend, StringInterner, Symbol};
            out.num(t.time(i, |i| {
                let mut names = StringInterner::<DefaultBackend>::default();
                i.ss.iter().fold(0, |s, x| mix(s, names.get_or_intern(x).to_usize() as u64))
            }))
        }),
        bench("hdr.record", "hdrhistogram", "Record 10,000 values, read 4 quantiles", Input::nums(delays(10000)), |i, t, out| {
            out.nums(t.time(i, |i| {
                let mut h = hdrhistogram::Histogram::<u64>::new_with_bounds(1, 1 << 30, 3).unwrap();
                i.xs.iter().for_each(|&x| h.record(x).unwrap());
                [0.5, 0.9, 0.99, 0.999].map(|q| h.value_at_quantile(q))
            }))
        }),
        bench("hdr.encode", "hdrhistogram", "Write a histogram of 10,000 values", Input::nums(delays(10000)), |i, t, out| {
            use hdrhistogram::serialization::{Serializer, V2Serializer};
            let mut h = hdrhistogram::Histogram::<u64>::new_with_bounds(1, 1 << 30, 3).unwrap();
            i.xs.iter().for_each(|&x| h.record(x).unwrap());
            out.bytes(&t.time(&h, |h| { let mut all = vec![]; V2Serializer::new().serialize(h, &mut all).unwrap(); all }))
        }),
        bench("atlas.allocate", "etagere", "Place 500 rectangles in 1024 x 1024", Input::nums(numbers(1000, 40)), |i, t, out| {
            out.num(t.time(i, |i| {
                let mut a = etagere::AtlasAllocator::new(etagere::size2(1024, 1024));
                i.xs.chunks(2).fold(0, |s, p| match a.allocate(etagere::size2(p[0] as i32 + 8, p[1] as i32 + 8)) {
                    Some(got) => mix(mix(s, got.rectangle.min.x as u64), got.rectangle.min.y as u64),
                    None => mix(s, 1),
                })
            }))
        }),
        bench("rope.edit", "ropey", "1,000 insertions and removals in 64 KiB", Input { s: prose(1 << 16), xs: numbers(1000, 60000), ..Input::default() }, |i, t, out| {
            out.text(&t.time(i, |i| {
                let mut r = ropey::Rope::from_str(&i.s);
                for (k, &at) in i.xs.iter().enumerate() {
                    if k % 2 == 0 { r.insert(at as usize, "edited\n") } else { r.remove(at as usize..at as usize + 6) }
                }
                r.to_string()
            }))
        }),
        bench("rope.lines", "ropey", "Read 500 lines and their positions in 64 KiB", Input { s: prose(1 << 16).replace(", ", "\n"), xs: numbers(500, 1000), ..Input::default() }, |i, t, out| {
            let r = ropey::Rope::from_str(&i.s);
            out.num(t.time(&(r, i), |(r, i)| i.xs.iter().fold(0, |s, &k| mix(mix(s, r.line_to_char(k as usize) as u64), r.line(k as usize).to_string().len() as u64))))
        }),
        bench("cassowary.layout", "cassowary", "A row of 30 boxes, resized 20 times", Input::nums(numbers(20, 1000)).n(30), |i, t, out| {
            use cassowary::{strength::*, Solver, Variable, WeightedRelation::*};
            t.time(i, |i| {
                let mut s = Solver::new();
                let edges: Vec<Variable> = (0..=i.n).map(|_| Variable::new()).collect();
                let end = edges[i.n as usize];
                s.add_constraint(edges[0] | EQ(REQUIRED) | 0.0).unwrap();
                for (k, p) in edges.windows(2).enumerate() {
                    s.add_constraint(p[1] - p[0] | GE(REQUIRED) | 10.0).unwrap();
                    s.add_constraint(p[1] - p[0] | EQ(WEAK * (k + 1) as f64) | 50.0).unwrap();
                }
                s.add_edit_variable(end, STRONG).unwrap();
                i.xs.iter().fold(vec![], |_, &x| { s.suggest_value(end, 1000.0 + x as f64).unwrap(); edges.iter().map(|&v| s.get_value(v)).collect::<Vec<f64>>() })
            }).into_iter().for_each(|x| out.near(x))
        }),
        bench("bm25.search", "bm25", "20 searches among 300 documents", Input::texts(prose(1 << 15).to_lowercase().replace(['\n', ',', '?', '.'], "").split(' ').collect::<Vec<_>>().chunks(12).take(320).map(|w| w.join(" ")).collect()).n(300), |i, t, out| {
            use bm25::{Document, SearchEngineBuilder};
            let documents: Vec<_> = i.ss[..i.n as usize].iter().enumerate().map(|(id, text)| Document::new(id as u64, text)).collect();
            let engine = SearchEngineBuilder::<u64, u64, Words>::with_tokenizer_and_documents(Words, documents).build();
            t.time(&(engine, i), |(engine, i)| i.ss[i.n as usize..].iter().map(|s| engine.search(s, 10).iter().map(|h| h.score as f64).sum::<f64>()).collect::<Vec<_>>()).into_iter().for_each(|x| out.near((x * 1e4).round()))
        }),
        bench("robust.orient2d", "robust", "10,000 triangles, half of them almost flat", Input::floats(places(60000).chunks(6).enumerate().flat_map(|(k, p)| if k % 2 == 0 { [p[0], p[1], p[2], p[3], p[4], p[5]] } else { [p[0], p[0], p[2], p[2], p[4], p[4] + 1e-13] }).collect()), |i, t, out| {
            use robust::{orient2d, Coord};
            out.nums(t.time(i, |i| i.fs.chunks(6).map(|p| orient2d(Coord { x: p[0], y: p[1] }, Coord { x: p[2], y: p[3] }, Coord { x: p[4], y: p[5] }).partial_cmp(&0.0).unwrap() as i8 as u64).collect::<Vec<_>>()))
        }),
        bench("stats.normal_cdf", "statrs", "2,000 values", Input::floats(floats(2000).iter().map(|x| x % 5.0).collect()), |i, t, out| {
            use statrs::distribution::{ContinuousCDF, Normal};
            let d = Normal::new(0.0, 1.0).unwrap();
            out.near(t.time(i, |i| i.fs.iter().map(|&x| d.cdf(x)).sum()))
        }),
        bench("stats.gamma_p", "statrs", "1,000 values", Input::floats(places(2000)), |i, t, out| {
            out.near(t.time(i, |i| i.fs.chunks(2).map(|p| statrs::function::gamma::gamma_lr(p[0] / 20.0 + 0.5, p[1] / 20.0 + 0.25)).sum()))
        }),
        bench("stats.student_quantile", "statrs", "200 values", Input::floats(places(200)), |i, t, out| {
            use statrs::distribution::{ContinuousCDF, StudentsT};
            let d = StudentsT::new(0.0, 1.0, 7.5).unwrap();
            t.time(i, |i| i.fs.iter().map(|&x| d.inverse_cdf((x + 1.0) / 1030.0)).collect::<Vec<_>>()).into_iter().for_each(|x| out.near(x))
        }),
        bench("lab.ciede2000", "deltae", "1,000 pairs of colours", Input::floats(places(6000)), |i, t, out| {
            use deltae::*;
            out.nums(t.time(i, |i| i.fs.chunks(6).map(|p| {
                let lab = |p: &[f64]| LabValue { l: (p[0] / 11.0) as f32, a: (p[1] / 11.0) as f32, b: (p[2] / 11.0) as f32 };
                *DeltaE::new(lab(p), lab(&p[3..]), DE2000).value()
            }).collect::<Vec<f32>>()).into_iter().map(|x| (x * 100.0).round() as u64))
        }),
        bench("langid.parse", "unic-langid", "Parse and maximise 1,000 tags", Input::texts(["en", "ja", "zh-TW", "sr-Cyrl", "pt-BR", "und-Arab", "de-1996", "zh-hant-hk", "en_US", "uz"].iter().cycle().take(1000).map(|s| s.to_string()).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| { let mut tag: unic_langid::LanguageIdentifier = s.parse().unwrap(); tag.maximize(); tag.to_string() }).collect::<Vec<_>>()))
        }),
        bench("rtree.bulk", "rstar", "Build a tree of 5,000 points", Input::floats(places(10000)), |i, t, out| {
            out.num(t.time(i, |i| -> Tree { rstar::RTree::bulk_load(i.fs.chunks(2).enumerate().map(|(k, p)| GeomWithData::new([p[0], p[1]], k as u64)).collect()) }).size() as u64)
        }),
        bench("rtree.insert", "rstar", "Insert 1,000 points one by one", Input::floats(places(2000)), |i, t, out| {
            out.num(t.time(i, |i| { let mut tree = Tree::new(); i.fs.chunks(2).enumerate().for_each(|(k, p)| tree.insert(GeomWithData::new([p[0], p[1]], k as u64))); tree }).size() as u64)
        }),
        bench("rtree.search", "rstar", "200 rectangles and 200 nearest points among 5,000", Input::floats(places(10000)), |i, t, out| {
            let tree: Tree = rstar::RTree::bulk_load(i.fs.chunks(2).enumerate().map(|(k, p)| GeomWithData::new([p[0], p[1]], k as u64)).collect());
            t.time(&(tree, i), |(tree, i)| i.fs[..400].chunks(2).map(|p| {
                let area = rstar::AABB::from_corners([p[0], p[1]], [p[0] + 50.0, p[1] + 50.0]);
                let near = tree.nearest_neighbor_iter_with_distance_2([p[0] + 0.1, p[1] + 0.1]).nth(4).unwrap().1;
                (tree.locate_in_envelope_intersecting(area).map(|p| p.data).sum::<u64>(), near)
            }).collect::<Vec<_>>()).into_iter().for_each(|(ids, near)| { out.num(ids); out.near(near) })
        }),
    ]
}
