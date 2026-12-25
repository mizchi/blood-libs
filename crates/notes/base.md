# 文字列・反復・数値・乱数

### itertools

`playground.itertools` · #19 · 隣り合う要素、組み合わせ、順列、重複の扱い。

```blood
let xs: Vec<u64> = [1, 2, 3]
let sums: Vec<u64> = []
playground.itertools.each_combination(xs, 2) { c => sums.push(c[0] + c[1]) }
sums // => [3, 4, 5]
playground.itertools.unique([3u64, 1, 3, 2, 1]) // => [3, 1, 2]
playground.itertools.run_lengths([7u64, 7, 9]) // => [(2, 7), (1, 9)]
```

違い: 反復子ではなく、スライスと関数を渡す形にした。関数には使い回す 1 本の配列を貸すので、組ごとの確保がない。

### winnow

`playground.winnow` · #35、nom #160 · 小さな読み取り器を組み合わせて構文を読む。

```blood
priv fn list(mut i: playground.winnow.Input) -> Vec<u64> fails { playground.winnow.Miss } {
    playground.winnow.literal(mut i, "[")?
    let out = playground.winnow.separated(mut i, 0, { mut i => try playground.winnow.uint(mut i) }, { mut i => try playground.winnow.literal(mut i, ",") })?
    playground.winnow.literal(mut i, "]")?
    out
}
playground.winnow.parse("[1,20,3]", { mut i => try list(mut i) })? // => [1, 20, 3]
let missed = match try playground.winnow.parse("[1 2]", { mut i => try list(mut i) }) { .Ok(_) => "", .Err(e) => e.describe("[1 2]") }
missed // => "line 1, column 3: expected `]`"
```

違い: 失敗の報告は、いちばん奥まで読めた候補のもの(winnow は最後の候補)。逐次入力には対応しない。

### smallvec

`playground.smallvec` · #33、tinyvec #138・arrayvec #230 · 少ないうちはヒープを使わない配列(`SmallVec`)と、上限のある配列(`ArrayVec`)。

```blood
let v = playground.smallvec.SmallVec.new<u64, [u64; 4]>()
for i in 0..4 { v.push(i) }
v.spilled() // => false
v.push(4)
v.spilled() // => true
v.view_of()[4] // => 4
```

違い: 容量は 2・4・8・16・32 から選ぶ。空にするとヒープから元の置き場所に戻る。

### shlex

`playground.shlex` · #34 · シェルの規則で単語に分け、引用符を付ける。

```blood
playground.shlex.split("cp 'my file' b\\ c # note")? // => ["cp", "my file", "b c"]
playground.shlex.join(["echo", "it's"])? // => "echo \"it's\""
```

違い: 単語の先頭にある `\` と改行の組は、シェルと同じく何も残さない(実物は空の単語を作る)。失敗には行番号が付く。

### heck

`playground.heck` · #39 · 名前の書き方を変える。

```blood
playground.heck.snake_case("XMLHttpRequest") // => "xml_http_request"
playground.heck.upper_camel_case("xml http-request") // => "XmlHttpRequest"
```

違い: 対になる字がない小文字と大文字の扱いが、Unicode の版の差で変わることがある。

### unicode-normalization

`playground.normalization` · #266、icu_normalizer #101 · NFC・NFD・NFKC・NFKD。

```blood
playground.normalization.nfc("e\u{301}") // => "é"
playground.normalization.nfkc("ﾊﾟ①") // => "パ1"
```

違い: 表は Unicode 18(実物は 16 か 17)。新しい版で足された字だけ結果が変わる。

### strsim

`playground.strsim` · #113 · 文字列の近さ。

```blood
playground.strsim.levenshtein("kitten", "sitting") // => 3
playground.strsim.osa_distance("ab", "ba") // => 1
playground.strsim.jaro_winkler("cheeseburger", "cheese fries") > 0.86 // => true
```

違い: `sorensen_dice` は隣り合う 2 バイトではなく 2 文字を数える。

### phf

標準の `const` の `Map` で足りる · #146 · コンパイル時に作る表。

```blood
const UNITS: Map<str, u64> = {
    let m = Map.new<str, u64>()
    m.insert("KiB", 1024)
    m.insert("MiB", 1048576)
    m
}
UNITS.get("KiB")? // => 1024
```

### unicode-segmentation

`playground.segmentation` · #232 · 単語と文の切れ目。書記素は標準にある。

```blood
playground.segmentation.words("Can't stop, won't.") // => ["Can't", "stop", "won't"]
playground.segmentation.split_sentences("Hi. It is 3.5 km.") // => ["Hi. ", "It is 3.5 km."]
```

### encoding_rs

`playground.encoding` · #267 · WHATWG の文字コード 39 種の読み書き。

```blood
let sjis = playground.encoding.for_label("shift_jis") ?? .Utf8
let bytes = playground.encoding.encode("日本", sjis).bytes
bytes // => [0x93u8, 0xFA, 0x96, 0x7B]
playground.encoding.decode(bytes, sjis).text // => "日本"
```

違い: 全体を一度に渡す。分けて渡す API はない。

### half

`playground.half` · #279 · 16 ビットの小数(IEEE 754 の binary16 と bfloat16)。

```blood
playground.half.F16.from_f32(0.1).to_f64() // => 0.0999755859375
```

違い: `f64` から `bf16` への変換を 1 回で正しく丸める(実物は 2 回丸めて、最後の桁がずれることがある)。

### num-complex

`playground.complex` · #317 · 複素数。

```blood
let z = playground.complex.parse("3+4i")?
z.norm() // => 5.0
"${z.mul(z)}" // => "-7.0+24.0i"
```

違い: `f64` だけ。範囲の端で実物が NaN にする `acosh`・`atanh` は無限大を返す。

### unicode-xid

`playground.ucd` · #318、unicode-properties #392、unicode-script #968 · 文字の分類・文字体系・識別子に使えるか。

```blood
playground.ucd.category('あ').code() // => "Lo"
playground.ucd.script('あ').name() // => "Hiragana"
playground.ucd.is_xid_start('_') // => false
```

### unicode-bidi

`playground.bidi` · #352 · 右から左に書く文字が混ざる行の並べ替え。

```blood
let text = "abc אבג 123"
playground.bidi.analyze(text, .None).reorder_line(text, 0, text.len()) // => "abc 123 גבא"
```

違い: 行末の空白を、段落の向きに戻す(UAX #9 の L1)。

### crc

`playground.crc` · #429 · 幅 3〜64 の CRC。カタログの名前か、多項式で選ぶ。

```blood
playground.crc.Crc.named("CRC-16/ARC").checksum(b"123456789") // => 0xBB3D
```

### stringprep

`playground.stringprep` · #437 · 認証や XMPP で使う、名前とパスワードの正規化。

```blood
playground.stringprep.saslprep("I\u{ad}X")? // => "IX"
```

### bs58

`playground.bs58` · #457 · Base58 と、検査値付きの Base58Check。

```blood
playground.bs58.encode(b"Hello World!") // => "2NEpo7TZRRrLZSi2U"
playground.bs58.decode(playground.bs58.encode(b"abc"))? // => b"abc"
```

### weezl

`playground.lzw` · #501 · GIF と TIFF の LZW 圧縮。

```blood
let packed = playground.lzw.encode(b"aaaaaaaaaa", playground.lzw.TIFF)?
playground.lzw.decode(packed, playground.lzw.TIFF, 100)? // => b"aaaaaaaaaa"
```

違い: 実物の圧縮は 17 番目の枝を捨てるので少し長くなる。どちらの出力も互いに読める。

### humantime

`playground.humantime` · #544 · `1h 30m` のような時間の読み書き。

```blood
playground.humantime.parse("1h 30m")?.ns // => 5400000000000
playground.humantime.format(std.time.seconds(90061)) // => "1day 1h 1m 1s"
```

違い: 小数の時間を正確に計算する。`i64` のナノ秒で表せる約 292 年が上限。

### textwrap

`playground.textwrap` · #588 · 段落の折り返し。

```blood
let options = playground.textwrap.Options.new(10)
playground.textwrap.wrap("To be, or not to be: that is the question", options) // => ["To be,", "or not to", "be: that", "is the", "question"]
playground.textwrap.dedent("  a\n    b\n") // => "a\n  b\n"
```

違い: 幅は書記素ごとに数える。改行位置の規則は新しい Unicode に従う。独自の分け方と、辞書によるハイフン付けはない。

### approx

`playground.approx` · #615、float-cmp #699 · 小数の「だいたい等しい」。

```blood
playground.approx.near(0.1 + 0.2, 0.3, playground.approx.F64) // => true
playground.approx.near(1.0, 1.001, playground.approx.F64) // => false
playground.approx.steps(1.0, 1.0000000000000002) // => 1
```

### color_quant

`playground.color_quant` · #648 · 画像の色を 256 色までに減らす(NeuQuant)。

```blood
let pixels: Vec<u8> = []
for i in 0..4096 { for c in (if i % 2 == 0 { [250u8, 10, 10, 255] } else { [10u8, 10, 250, 255] }) { pixels.push(c) } }
let palette = playground.color_quant.Palette.learn(pixels, 64, 1)
let index = palette.indices(pixels)
index[0] == index[2] && index[0] != index[1] // => true
```

違い: 色を探すとき、いちばん近い色を必ず選ぶ(実物は緑の近さで打ち切り、少し離れた色を選ぶことがある)。

### email_address

`playground.email` · #673 · メールアドレスの検査と分解。

```blood
let a = playground.email.parse("\"a b\"@Example.com")?
a.domain() // => "example.com"
playground.email.parse_mailbox("Alice <alice@example.com>")?.0 // => "Alice"
```

違い: ドメインは小文字にそろえる。`uri` は RFC 6068 に従って記号を直す。

### cobs

`playground.cobs` · #718 · 0 を含まないバイト列への変換。通信の区切りに使う。

```blood
playground.cobs.encode([1u8, 0, 2]) // => [2u8, 1, 2, 2]
```

### rand_pcg

`playground.rng` · #314、rand_xorshift #414、rand_xoshiro #733 · 種から同じ列を出す乱数。Rust 版と同じ値になる。

```blood
let r = playground.rng.Pcg32.new(42, 54)
r.next_u32() // => 0xA15C02B7
```

### bzip2

`playground.bzip2` · #794 · bzip2 の圧縮と展開。圧縮結果は libbzip2 とバイト単位で同じ。

```blood
let packed = playground.bzip2.compress(b"hello hello hello", 9)
playground.bzip2.decompress(packed, 1000)? // => b"hello hello hello"
```

違い: 1990 年代の乱数化されたブロックは読まない。末尾の余分なデータは失敗にする。

### rand_distr

`playground.distr` · #804 · 正規・ガンマ・ポアソンなどの分布と、重み付きの選択。

```blood
let r = playground.rng.Pcg64Mcg.seeded(1)
let x = playground.distr.normal(mut r, 0.0, 1.0)
x.abs() < 10.0 // => true
let dice = playground.distr.Weighted.new([0.0, 1.0])
dice.pick(mut r) // => 1
```

### ndarray

`playground.ndarray` · #847 · 多次元の配列。切り出しと転置は写さない。

```blood
let a = playground.ndarray.Array.from_fn([2, 3]) { at => at[0] * 10 + at[1] }
a.view().transpose().at([2, 1]) // => 12
a.view().slice(1, 0, 3, 2).to_array().elements() // => [0, 2, 10, 12]
```

違い: 軸は 6 本まで。行列の積は `f64` だけ。Blood 0.0.22 では、関数の中で作ったビューを関数から返せない。

### unicode-linebreak

`playground.linebreak` · #857 · 行を折ってよい位置(UAX #14)。

```blood
[b.at for b in playground.linebreak.linebreaks("a b\n今日")] // => [2, 4, 7, 10]
```

違い: タイ語・ラオ語・クメール語・ビルマ語は、辞書がないので語の途中で折らない。

### unicode-truncate

`playground.truncate` · #906 · 表示幅で切る、そろえる。

```blood
playground.truncate.start("日本語", 5) // => "日本"
playground.truncate.fit("ab", 5, .Right) // => "   ab"
```

違い: 中央を切り出すときに、実物が異常終了する入力でも動く。

### ryu-js

`playground.js_number` · #928 · JavaScript と同じ数の書き方。

```blood
playground.js_number.to_str(1e21) // => "1e+21"
playground.js_number.to_fixed(1.005, 2) // => "1.00"
```

### seahash

`playground.seahash` · #929 · 速い非暗号ハッシュ。

```blood
playground.seahash.hash(b"to be or not to be") // => 1988685042348123509
```

### smawk

`playground.smawk` · #957 · 全体単調な行列の、各列の最小値の位置を線形時間で求める。

```blood
playground.smawk.row_minima(3, 3, { (i: u64, j: u64) -> u64 => if i > j { i - j } else { j - i } }) // => [0, 1, 2]
```

### sketches-ddsketch

`playground.ddsketch` · #967 · 少ないメモリで分位数を見積もる。誤差は値の割合で決まる。

```blood
let s = playground.ddsketch.Sketch.default()
for i in 1..1001 { s.add(i.to_f64()) }
let p99 = s.quantile(0.99) ?? 0.0
(p99 - 990.0).abs() < 10.0 // => true
```

違い: 読み込みで、数や番号が壊れたデータを拒む。

### unit-prefix

`playground.unit_prefix` · #988 · `k`・`Mi` などの接頭辞。

```blood
let s = playground.unit_prefix.binary(1536.0)
s.symbol() // => "Ki"
```
