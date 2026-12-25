# Data structures, statistics, geometry and language tags

### primal-check

`playground.primes` · #1669 · Primality tests for 64-bit integers (never wrong), factorization, and detection of perfect powers.

```blood
playground.primes.is_prime(18446744073709551557) // => true
playground.primes.factor(360) // => [(2, 3), (3, 2), (5, 1)]
playground.primes.prime_power(1 << 63) // => .Some((2, 63))
```

Differences: Factorization (Pollard's rho) is not in the crate and was added.

### bimap

`playground.bimap` · #1741 · A one-to-one table that can be looked up by the value on either side.

```blood
let ports: playground.bimap.BiMap<str, u64> = playground.bimap.BiMap.new()
let _ = ports.insert("https", 443)
assert ports.right_of("https") is .Some(443)
assert ports.left_of(443) is .Some("https")
```

Differences: Only the version based on hashing. `Replaced`, which corresponds to `Overwritten`, returns only the values that were removed.

### priority-queue

`playground.priority_queue` · #2310 · A priority queue whose waiting items can be found by key, given another priority or removed.

```blood
let q: playground.priority_queue.PriorityQueue<str, u64> = playground.priority_queue.PriorityQueue.new()
let _ = q.push("mail", 3)
let _ = q.push("backup", 1)
q.change("backup", 10) // => .Some(1)
q.pop() // => .Some(("backup", 10))
```

Differences: There is no `DoublePriorityQueue`, which takes from both ends.

### rangemap

`playground.rangemap` · #1061 · Maps and sets keyed by ranges. Adjacent ranges with the same value join, and a new range cuts into the old ones.

```blood
let m: playground.rangemap.RangeMap<u64, str> = playground.rangemap.RangeMap.new()
m.insert(0, 10, "low")
m.insert(4, 6, "high")
[(s.start, s.end) for s in m.spans()] // => [(0, 4), (4, 6), (6, 10)]
```

Differences: An empty range is ignored instead of causing a panic. The union of sets also joins ranges that only touch (`union` in the Rust version does not).

### ena

`playground.union_find` · #1347 · A disjoint-set structure with a value for each set. You can merge as an experiment and go back to a snapshot if it does not work out.

```blood
let u: playground.union_find.UnionFind<u64> = playground.union_find.UnionFind.new()
let (a, b) = (u.add(3), u.add(4))
let before = u.snapshot()
u.union(a, b) { x, y => x + y }
assert u.same(a, b) && u.value(b) == 7
u.rollback(move before)
u.same(a, b) // => false
```

Differences: How to combine values is passed as a closure, not as a trait.

### string-interner

`playground.interner` · #2172 · Gives equal strings the same small number. The text is packed into one buffer.

```blood
let names = playground.interner.Interner.new()
let a = names.intern("alpha")
let _ = names.intern("beta")
names.intern("alpha") // => a
assert names.resolve(a) is .Some("alpha")
```

### hdrhistogram

`playground.hdr` · #1148 · A histogram that counts values over a wide range with a fixed number of significant digits. Quantiles, merging, subtraction, and the V2 format (also compressed with zlib).

```blood
let h = playground.hdr.Histogram.new()
for ms in 1u64..=1000 { h.record(ms * 1000)? }
h.quantile(0.5) // => 500223
let back = playground.hdr.decode(h.encode_compressed())?
back.quantile(0.99) // => 990207
```

Differences: Counts are `u64` only. The upper end of the buckets that use bit 63 is right (it is 1 too small in the Rust version). A failed `subtract` changes nothing (the Rust version subtracts part of it).
The 1.0 quantile does not become 0 when the count exceeds 2^53. Compressed data is checked down to the zlib checksum. The interval log (text) is not included.

### etagere

`playground.atlas` · #2471 · Allocates small rectangles inside a large area, in shelves. Used to gather glyphs or sprites into one texture.

```blood
let sheet = playground.atlas.Atlas.new(256, 256)
let .Some(glyph) = sheet.allocate(10, 14) else { assert false; return }
let .Some(next) = sheet.allocate(20, 16) else { assert false; return }
(next.rect.x, next.rect.y) // => (10, 0)
sheet.free(glyph.id) // => true
```

Differences: Rectangles go to the same places as with `AtlasAllocator` in the Rust version. There is no `BucketedAtlasAllocator`. A shelf exactly 65535 high can be used too (not in the Rust version).

### rstar

`playground.rtree` · #1298 · An R*-tree. Out of many boxes or points, it quickly finds those that overlap, lie inside, or are near. In two and three dimensions.

```blood
let towns: playground.rtree.RTree<[f64; 2], str> = playground.rtree.RTree.new()
let _ = towns.insert(playground.rtree.Bounds.at([18.1, 59.3]), "Stockholm")
let _ = towns.insert(playground.rtree.Bounds.at([12.6, 55.7]), "Copenhagen")
let (id, _) = towns.nearest([11.0, 57.0])[0]
assert towns.value(id) is .Some("Copenhagen")
```

Differences: Items are referred to by number, also for removal. There is no joining of two trees, and there are no shapes such as segments or circles.

### ropey

`playground.rope` · #2418 · A string suited to editing long documents. Inserting, deleting, cutting and pasting are fast, and so is converting between positions in characters, bytes, UTF-16 and lines.

```blood
let r = playground.rope.Rope.new("one\ntwo\nthree")
r.replace(0, 3, "zero")?
r.line(0)? // => "zero\n"
r.convert(2, .Line, .Char)? // => 9
r.slice(5, 8)? // => "two"
```

Differences: All position conversions are in one function, `convert`. Parts are returned as `str`; there is no borrowed `RopeSlice`. Cloning copies the whole text.

### cassowary

`playground.cassowary` · #1416 · Solves linear constraints of different strengths. Suited to laying out the parts of a window: adding and removing constraints or changing values takes little work.

```blood
let s = playground.cassowary.Solver.new()
let (window, side, main) = (s.variable(), s.variable(), s.variable())
s.add([(side, 1.0), (main, 1.0), (window, -1.0)], .Equal, 0.0)?
s.add([(side, 1.0)], .AtLeast, 100.0)?
s.suggest(window, 800.0)?
s.value(side) + s.value(main) // => 800.0
```

Differences: After refusing a constraint that cannot be met, the solution is as it was (the Rust version leaves traces that can upset later answers). When there are several solutions, the choice is always the same.
`suggest` also covers edit variables. Expressions cannot be built with operators.

### bm25

`playground.bm25` · #2763 · Ranks documents by how well they match the words of a query (Okapi BM25).

```blood
let index = playground.bm25.Index.new()
let _ = index.add("the cat sat on the mat".split(" "))
let short = index.add("the cat slept".split(" "))
let best = index.search(["cat", "slept"])[0]
best.0 // => short
```

Differences: Splitting text into words is up to the caller. The average document length is taken from the documents present after each insertion or removal (it can also be fixed). Scores are `f64`.

### robust

`playground.robust` · #1993 · Decides the orientation of points, and whether a point is inside a circle or sphere, without being misled by rounding errors (Shewchuk's predicates).

```blood
playground.robust.orient2d([0.0, 0.0], [1.0, 1.0], [2.0, 2.0]) // => 0.0
assert playground.robust.in_circle([1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -0.9999999999999999]) > 0.0
```

Differences: There are only two stages, a fast estimate and an exact computation. The signs are the same. The magnitude is approximate on both sides and may not agree.

### statrs

`playground.stats` · #1679 · The density, cumulative probability, quantiles, mean and variance of 22 distributions (normal, gamma, beta, t, F, binomial, Poisson and others), and the gamma, beta and error functions with their inverses.

```blood
let height = playground.stats.Distribution.Normal { mean: 170.0, deviation: 8.0 }
assert (height.survival(186.0) - 0.0227501319481792).abs() < 0.000000000000001
let coins = playground.stats.Distribution.Binomial { n: 10, p: 0.5 }
coins.quantile(0.5) // => 5.0
playground.stats.gamma(5.0) // => 24.0
```

Differences: Distributions are one enum. Unsuitable arguments give NaN, not an error. Densities for large shape values (infinite or NaN in the Rust version) and
quantiles found by searching (more than 10% off at times in the Rust version) are more accurate here. The geometric distribution is the number of failures before the first success, 1 less than in the Rust version.
The gamma distribution takes a scale, not a rate. Random numbers are in `playground.distr`. There are no multivariate or empirical distributions and no kernel density estimation.

### deltae

`playground.lab` · #1446 · How different two colours look (CIEDE2000, CIE94, CMC and CIE76), and conversion between L\*a\*b\*, LCh and XYZ.

```blood
let (pink, blue) = (playground.lab.Lab { l: 50.0, a: 2.5, b: 0.0 }, playground.lab.Lab { l: 50.0, a: 0.0, b: -2.5 })
assert (pink.difference(blue) - 4.3065).abs() < 0.0001
pink.difference(pink, .Cie76) // => 0.0
playground.lab.Lab.of_xyz([0.9642, 1.0, 0.8251]).l // => 100.0
```

Differences: Computes in `f64`, not `f32`. The Rust version gets a sign wrong in CIEDE2000 when the hue decreases by more than 180 degrees, so the value is off,
and can return NaN from CIE94 or CMC for two colours that differ only in chroma. Both are corrected here. The white of XYZ can be changed with an argument.
There is no reading from strings, no range check and no rounding.

### unic-langid

`playground.langid` · #1726 · Reads language tags such as `zh-Hant-TW` (BCP 47), writes them in canonical form, matches them, and fills in the missing parts (CLDR 44).

```blood
let tag = playground.langid.parse("ZH_tw")?
"$tag" // => "zh-TW"
"${tag.maximize()}" // => "zh-Hant-TW"
"${playground.langid.parse("en-Latn-US")?.minimize()}" // => "en"
playground.langid.parse("zh")?.matches(tag) // => true
```

Differences: Variants that the standard does not allow, such as those in `en-US-abcd` or `en-1$$$`, are refused, though the Rust version accepts them. When a tag cannot be made shorter, `minimize`
returns it with its parts filled in, not as it was (`und-Elba-US` gives `sq-Elba-US`). `region` is a reserved word in Blood, so it is called `territory`.
There is nothing to tell the direction of the script.
