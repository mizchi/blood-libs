# データ構造・統計・幾何・言語タグ

### primal-check

`playground.primes` · #1669 · 64 ビット整数の素数判定(誤りなし)、素因数分解、べき乗の判定。

```blood
playground.primes.is_prime(18446744073709551557) // => true
playground.primes.factor(360) // => [(2, 3), (3, 2), (5, 1)]
playground.primes.prime_power(1 << 63) // => .Some((2, 63))
```

違い: 素因数分解(ポラードのロー法)は crate になく、足したもの。

### bimap

`playground.bimap` · #1741 · 左右どちらの値からも引ける、一対一の対応表。

```blood
let ports: playground.bimap.BiMap<str, u64> = playground.bimap.BiMap.new()
let _ = ports.insert("https", 443)
assert ports.right_of("https") is .Some(443)
assert ports.left_of(443) is .Some("https")
```

違い: ハッシュ版だけ。`Overwritten` に当たる `Replaced` は、消えた側の値だけを返す。

### priority-queue

`playground.priority_queue` · #2310 · 待っている項目を鍵で見つけ、優先度を変えたり取り除いたりできる優先度付きキュー。

```blood
let q: playground.priority_queue.PriorityQueue<str, u64> = playground.priority_queue.PriorityQueue.new()
let _ = q.push("mail", 3)
let _ = q.push("backup", 1)
q.change("backup", 10) // => .Some(1)
q.pop() // => .Some(("backup", 10))
```

違い: 両端から取り出す `DoublePriorityQueue` はない。

### rangemap

`playground.rangemap` · #1061 · 範囲を鍵とする表と集合。隣り合う同じ値はつながり、新しい範囲は古い範囲を切る。

```blood
let m: playground.rangemap.RangeMap<u64, str> = playground.rangemap.RangeMap.new()
m.insert(0, 10, "low")
m.insert(4, 6, "high")
[(s.start, s.end) for s in m.spans()] // => [(0, 4), (4, 6), (6, 10)]
```

違い: 空の範囲は panic せずに無視する。集合の和は、接するだけの範囲もつなぐ(Rust 版の `union` はつながない)。

### ena

`playground.union_find` · #1347 · 集合ごとに値を持つ素集合データ構造。試しに併合して、だめならスナップショットへ戻せる。

```blood
let u: playground.union_find.UnionFind<u64> = playground.union_find.UnionFind.new()
let (a, b) = (u.add(3), u.add(4))
let before = u.snapshot()
u.union(a, b) { x, y => x + y }
assert u.same(a, b) && u.value(b) == 7
u.rollback(move before)
u.same(a, b) // => false
```

違い: 値の合わせ方は trait ではなくクロージャで渡す。

### string-interner

`playground.interner` · #2172 · 同じ文字列に同じ小さな番号を付ける。文字は 1 つのバッファに詰める。

```blood
let names = playground.interner.Interner.new()
let a = names.intern("alpha")
let _ = names.intern("beta")
names.intern("alpha") // => a
assert names.resolve(a) is .Some("alpha")
```

### hdrhistogram

`playground.hdr` · #1148 · 広い範囲の値を決まった有効桁数で数えるヒストグラム。分位数、併合、引き算、V2 形式(zlib 圧縮も)の読み書き。

```blood
let h = playground.hdr.Histogram.new()
for ms in 1u64..=1000 { h.record(ms * 1000)? }
h.quantile(0.5) // => 500223
let back = playground.hdr.decode(h.encode_compressed())?
back.quantile(0.99) // => 990207
```

違い: 個数は u64 だけ。63 ビット目を使う枠の上端が正しい(Rust 版は 1 小さい)。`subtract` は失敗したら何も変えない(Rust 版は途中まで引く)。
個数が 2^53 を超えても 1.0 分位が 0 にならない。圧縮した記録は zlib の検査和まで確かめる。区間ログ(テキスト)は入れていない。

### etagere

`playground.atlas` · #2471 · 大きな面に小さな長方形を詰める棚式の割り当て。グリフやスプライトを 1 枚のテクスチャに集めるのに使う。

```blood
let sheet = playground.atlas.Atlas.new(256, 256)
let .Some(glyph) = sheet.allocate(10, 14) else { assert false; return }
let .Some(next) = sheet.allocate(20, 16) else { assert false; return }
(next.rect.x, next.rect.y) // => (10, 0)
sheet.free(glyph.id) // => true
```

違い: 置く場所は Rust 版の `AtlasAllocator` と同じ。`BucketedAtlasAllocator` はない。高さがちょうど 65535 の棚も使える(Rust 版は使えない)。

### rstar

`playground.rtree` · #1298 · R*-tree。たくさんの箱や点から、重なるもの・中にあるもの・近いものを速く探す。二次元と三次元。

```blood
let towns: playground.rtree.RTree<[f64; 2], str> = playground.rtree.RTree.new()
let _ = towns.insert(playground.rtree.Bounds.at([18.1, 59.3]), "Stockholm")
let _ = towns.insert(playground.rtree.Bounds.at([12.6, 55.7]), "Copenhagen")
let (id, _) = towns.nearest([11.0, 57.0])[0]
assert towns.value(id) is .Some("Copenhagen")
```

違い: 項目は番号で指す(取り除くのも番号で行う)。二つの木の突き合わせと、線分や円などの図形はない。

### ropey

`playground.rope` · #2418 · 長い文書の編集に向く文字列。挿入・削除・切り貼りと、文字・バイト・UTF-16・行の位置の変換が速い。

```blood
let r = playground.rope.Rope.new("one\ntwo\nthree")
r.replace(0, 3, "zero")?
r.line(0)? // => "zero\n"
r.convert(2, .Line, .Char)? // => 9
r.slice(5, 8)? // => "two"
```

違い: 位置の変換は `convert` 1 つにまとめた。部分は `str` で返し、借りたままの `RopeSlice` はない。複製は全体を写す。

### cassowary

`playground.cassowary` · #1416 · 強さの違う一次の制約を解く。窓の部品の配置に向き、制約の出し入れや値の変更に少ない手間で追いつく。

```blood
let s = playground.cassowary.Solver.new()
let (window, side, main) = (s.variable(), s.variable(), s.variable())
s.add([(side, 1.0), (main, 1.0), (window, -1.0)], .Equal, 0.0)?
s.add([(side, 1.0)], .AtLeast, 100.0)?
s.suggest(window, 800.0)?
s.value(side) + s.value(main) // => 800.0
```

違い: 満たせない制約を断ったとき、解は元のまま(Rust 版は跡が残り、その後の答えが狂うことがある)。解がいくつもあるときの選び方はいつも同じ。
編集用の変数は `suggest` が兼ねる。式を演算子で組み立てる書き方はない。

### bm25

`playground.bm25` · #2763 · 文書を、問い合わせの語との合い具合で並べる(Okapi BM25)。

```blood
let index = playground.bm25.Index.new()
let _ = index.add("the cat sat on the mat".split(" "))
let short = index.add("the cat slept".split(" "))
let best = index.search(["cat", "slept"])[0]
best.0 // => short
```

違い: 語への切り分けは呼び出し側で行う。文書の長さの平均は、出し入れのたびに今ある文書から取る(固定もできる)。点数は f64。

### robust

`playground.robust` · #1993 · 点の並びの向きや、円・球の内外を、丸めの誤差で間違えずに判定する(Shewchuk の述語)。

```blood
playground.robust.orient2d([0.0, 0.0], [1.0, 1.0], [2.0, 2.0]) // => 0.0
assert playground.robust.in_circle([1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -0.9999999999999999]) > 0.0
```

違い: 段階を「速い見積もり」と「誤差のない計算」の 2 つに減らした。符号は同じ。大きさはどちらもおよその値で、一致しないことがある。

### statrs

`playground.stats` · #1679 · 正規・ガンマ・ベータ・t・F・二項・ポアソンなど 22 の分布の密度、累積、分位数、平均、分散と、ガンマ・ベータ・誤差関数とその逆関数。

```blood
let height = playground.stats.Distribution.Normal { mean: 170.0, deviation: 8.0 }
assert (height.survival(186.0) - 0.0227501319481792).abs() < 0.000000000000001
let coins = playground.stats.Distribution.Binomial { n: 10, p: 0.5 }
coins.quantile(0.5) // => 5.0
playground.stats.gamma(5.0) // => 24.0
```

違い: 分布は 1 つの enum。合わない引数には、失敗ではなく NaN を返す。大きな形の値での密度(Rust 版は無限大や NaN になる)と、
探して求める分位数(Rust 版は 1 割以上ずれることがある)は、こちらの方が正確。幾何分布は最初の成功までの失敗の数で、Rust 版より 1 小さい。
ガンマ分布は率ではなく尺度で表す。乱数は `playground.distr`。多変量の分布、経験分布、カーネル密度推定はない。

### deltae

`playground.lab` · #1446 · 2 つの色がどれだけ違って見えるか(CIEDE2000、CIE94、CMC、CIE76)と、L*a*b*・LCh・XYZ の間の変換。

```blood
let (pink, blue) = (playground.lab.Lab { l: 50.0, a: 2.5, b: 0.0 }, playground.lab.Lab { l: 50.0, a: 0.0, b: -2.5 })
assert (pink.difference(blue) - 4.3065).abs() < 0.0001
pink.difference(pink, .Cie76) // => 0.0
playground.lab.Lab.of_xyz([0.9642, 1.0, 0.8251]).l // => 100.0
```

違い: f32 ではなく f64 で計算する。Rust 版は、色相が 180 度より大きく減る向きの CIEDE2000 で符号を誤って値がずれ、
彩度だけが違う 2 色の CIE94 や CMC で NaN を返すことがあるが、どちらも直してある。XYZ の白は引数で変えられる。
文字列からの読み取り、値の範囲の検査、丸めはない。

### unic-langid

`playground.langid` · #1726 · `zh-Hant-TW` のような言語タグ(BCP 47)の読み取り、標準の書き方、照合、足りない部分の補完(CLDR 44)。

```blood
let tag = playground.langid.parse("ZH_tw")?
"$tag" // => "zh-TW"
"${tag.maximize()}" // => "zh-Hant-TW"
"${playground.langid.parse("en-Latn-US")?.minimize()}" // => "en"
playground.langid.parse("zh")?.matches(tag) // => true
```

違い: Rust 版が受け入れる `en-US-abcd` や `en-1$$$` のような、規格にない異形の名は断る。これより短くできないタグを `minimize` すると、
元のままではなく、補ったものを返す(`und-Elba-US` は `sq-Elba-US`)。`region` は Blood の予約語なので `territory` と呼ぶ。
文字の向きの判定はない。
