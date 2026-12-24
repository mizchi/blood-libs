# crates.io の上位 crate を Blood に移植する

crates.io の上位を順に見て、Blood 0.0.22 の `std` にも公式の `pkg/*` にもないものを [`crates/`](crates) に移植した。いま 156 個ある。実行時に Rust は不要。元の crate との比較にだけ使う。

- [順位と選び方](#順位と選び方)
- [移植した crate](#移植した-crate)
- [Blood にあるので移植しなかった crate](#blood-にあるので移植しなかった-crate)
- [まだない crate](#まだない-crate)
- [元の crate と比べる](#元の-crate-と比べる)
- [ライセンス](#ライセンス)

使い方と、元の crate との違いは分野ごとの文書にある。例はどれもテストとして動く。

- [文字列・反復・数値・乱数](crates/notes/base.md)(43 件)
- [Web・設定・serde の形式・シンボル名](crates/notes/web.md)(13 件)
- [データ形式と HTTP](crates/notes/formats.md)(20 件)
- [文字列の加工・表示・雛形](crates/notes/strings.md)(20 件)
- [データ構造・統計・幾何・言語タグ](crates/notes/data.md)(16 件)
- [画像・音声・文書のファイル](crates/notes/media.md)(14 件)
- [暗号・ハッシュ・符号](crates/notes/crypto.md)(30 件)

## 順位と選び方

順位は 2026-12-24 時点の、最近 90 日のダウンロード数によるもの(crates.io の `sort=recent-downloads`)。1〜1000 位を上から見て、次に 1001〜3000 位から足した。

外したのは次のもの。

- `std` か `pkg/*` に同じ機能があるもの([一覧](#blood-にあるので移植しなかった-crate))
- Rust の言語やコンパイラーのためのもの(`syn`、`thiserror`、`pin-project` など)
- OS や C ライブラリーへの橋渡し(`libc`、`windows-sys`、`openssl-sys`、`objc2` など)
- 通信先のサービスや大きな実行環境に結び付いたもの(`aws-sdk-*`、`tokio`、`wasmparser` など)

移植は API の写しではない。引数の既定値、`fails`、スライスと関数を使う、Blood の書き方に合わせた。モジュール名は `playground.<ファイル名>`。

## 移植した crate

| 順位 | crate | モジュール | できること |
| ---: | --- | --- | --- |
| 19 | [`itertools`](crates/notes/base.md) | `playground.itertools` | 隣り合う要素、組み合わせ、順列、重複の扱い |
| 33 | [`smallvec`](crates/notes/base.md) | `playground.smallvec` | 少ないうちはヒープを使わない配列(`SmallVec`)と、上限のある配列(`ArrayVec`) |
| 34 | [`shlex`](crates/notes/base.md) | `playground.shlex` | シェルの規則で単語に分け、引用符を付ける |
| 35 | [`winnow`](crates/notes/base.md) | `playground.winnow` | 小さな読み取り器を組み合わせて構文を読む |
| 39 | [`heck`](crates/notes/base.md) | `playground.heck` | 名前の書き方を変える |
| 101 | [`icu_normalizer`](crates/notes/base.md) | `playground.normalization` | NFC・NFD・NFKC・NFKD |
| 113 | [`strsim`](crates/notes/base.md) | `playground.strsim` | 文字列の近さ |
| 138 | [`tinyvec`](crates/notes/base.md) | `playground.smallvec` | 少ないうちはヒープを使わない配列(`SmallVec`)と、上限のある配列(`ArrayVec`) |
| 160 | [`nom`](crates/notes/base.md) | `playground.winnow` | 小さな読み取り器を組み合わせて構文を読む |
| 230 | [`arrayvec`](crates/notes/base.md) | `playground.smallvec` | 少ないうちはヒープを使わない配列(`SmallVec`)と、上限のある配列(`ArrayVec`) |
| 232 | [`unicode-segmentation`](crates/notes/base.md) | `playground.segmentation` | 単語と文の切れ目 |
| 266 | [`unicode-normalization`](crates/notes/base.md) | `playground.normalization` | NFC・NFD・NFKC・NFKD |
| 267 | [`encoding_rs`](crates/notes/base.md) | `playground.encoding` | WHATWG の文字コード 39 種の読み書き |
| 279 | [`half`](crates/notes/base.md) | `playground.half` | 16 ビットの小数(IEEE 754 の binary16 と bfloat16) |
| 307 | [`aes`](crates/notes/crypto.md) | `playground.aes` | AES-128・192・256 のブロック暗号 |
| 314 | [`rand_pcg`](crates/notes/base.md) | `playground.rng` | 種から同じ列を出す乱数 |
| 317 | [`num-complex`](crates/notes/base.md) | `playground.complex` | 複素数 |
| 318 | [`unicode-xid`](crates/notes/base.md) | `playground.ucd` | 文字の分類・文字体系・識別子に使えるか |
| 352 | [`unicode-bidi`](crates/notes/base.md) | `playground.bidi` | 右から左に書く文字が混ざる行の並べ替え |
| 382 | [`rustc-demangle`](crates/notes/web.md) | `playground.demangle` | Rust のシンボル名を読める形に戻す |
| 392 | [`unicode-properties`](crates/notes/base.md) | `playground.ucd` | 文字の分類・文字体系・識別子に使えるか |
| 414 | [`rand_xorshift`](crates/notes/base.md) | `playground.rng` | 種から同じ列を出す乱数 |
| 417 | [`ctr`](crates/notes/crypto.md) | `playground.cipher` | ブロック暗号のモード |
| 429 | [`crc`](crates/notes/base.md) | `playground.crc` | 幅 3〜64 の CRC |
| 437 | [`stringprep`](crates/notes/base.md) | `playground.stringprep` | 認証や XMPP で使う、名前とパスワードの正規化 |
| 457 | [`bs58`](crates/notes/base.md) | `playground.bs58` | Base58 と、検査値付きの Base58Check |
| 472 | [`borsh`](crates/notes/formats.md) | `playground.borsh` | NEAR や Solana の Borsh |
| 498 | [`bincode`](crates/notes/web.md) | `playground.bincode` | Rust のプログラムが serde で書くバイナリ |
| 501 | [`weezl`](crates/notes/base.md) | `playground.lzw` | GIF と TIFF の LZW 圧縮 |
| 531 | [`tinytemplate`](crates/notes/strings.md) | `playground.tinytemplate` | 分岐と繰り返しだけの小さなテンプレート |
| 544 | [`humantime`](crates/notes/base.md) | `playground.humantime` | `1h 30m` のような時間の読み書き |
| 548 | [`cbc`](crates/notes/crypto.md) | `playground.cipher` | ブロック暗号のモード |
| 564 | [`markup5ever`](crates/notes/web.md) | `playground.html` | HTML を、ブラウザーと同じ決まりで木にして、書き出す |
| 569 | [`html5ever`](crates/notes/web.md) | `playground.html` | HTML を、ブラウザーと同じ決まりで木にして、書き出す |
| 588 | [`textwrap`](crates/notes/base.md) | `playground.textwrap` | 段落の折り返し |
| 596 | [`zopfli`](crates/notes/media.md) | `playground.zopfli` | 時間をかけて、できるだけ小さい Deflate・zlib・gzip を作る |
| 615 | [`approx`](crates/notes/base.md) | `playground.approx` | 小数の「だいたい等しい」 |
| 648 | [`color_quant`](crates/notes/base.md) | `playground.color_quant` | 画像の色を 256 色までに減らす(NeuQuant) |
| 661 | [`tiff`](crates/notes/media.md) | `playground.tiff` | TIFF と BigTIFF の画像を読む |
| 673 | [`email_address`](crates/notes/base.md) | `playground.email` | メールアドレスの検査と分解 |
| 699 | [`float-cmp`](crates/notes/base.md) | `playground.approx` | 小数の「だいたい等しい」 |
| 704 | [`jsonschema`](crates/notes/formats.md) | `playground.json_schema` | JSON の値が JSON Schema(draft 2020-12)の規則に合うかを調べ、破られた規則の場所を返す |
| 715 | [`cssparser`](crates/notes/web.md) | `playground.css` | CSS の字句、規則と宣言、`2n+1` の読み取り |
| 717 | [`ttf-parser`](crates/notes/media.md) | `playground.ttf` | TrueType と OpenType のフォントから、寸法・名前・文字のグリフ・グリフの線を読む |
| 718 | [`cobs`](crates/notes/base.md) | `playground.cobs` | 0 を含まないバイト列への変換 |
| 724 | [`postcard`](crates/notes/web.md) | `playground.bincode` | Rust のプログラムが serde で書くバイナリ |
| 730 | [`iri-string`](crates/notes/formats.md) | `playground.iri` | RFC 3986 の URI と RFC 3987 の IRI を読み、相対参照の解決と正規化をする |
| 733 | [`rand_xoshiro`](crates/notes/base.md) | `playground.rng` | 種から同じ列を出す乱数 |
| 735 | [`fax`](crates/notes/media.md) | `playground.fax` | ファクスの白黒画像(CCITT Group 3 と Group 4)を読み書きする |
| 751 | [`plist`](crates/notes/formats.md) | `playground.plist` | Apple の設定ファイル(plist)を、XML とバイナリーのどちらの形でも読み書きする |
| 791 | [`selectors`](crates/notes/web.md) | `playground.selectors` | CSS のセレクタで木を探す |
| 794 | [`bzip2`](crates/notes/base.md) | `playground.bzip2` | bzip2 の圧縮と展開 |
| 795 | [`termtree`](crates/notes/strings.md) | `playground.tree` | 罫線で描く木 |
| 799 | [`json-patch`](crates/notes/web.md) | `playground.json_patch` | JSON の差分を作り、当てる(RFC 6902 と、Merge Patch の RFC 7396) |
| 804 | [`rand_distr`](crates/notes/base.md) | `playground.distr` | 正規・ガンマ・ポアソンなどの分布と、重み付きの選択 |
| 817 | [`jsonptr`](crates/notes/web.md) | `playground.json_patch` | JSON の中の場所を `/a/0/b` の形で指す(RFC 6901) |
| 833 | [`annotate-snippets`](crates/notes/strings.md) | `playground.diagnostic` | 原文の位置を指すエラー表示 |
| 845 | [`multer`](crates/notes/formats.md) | `playground.multipart` | ブラウザーがファイルを送る multipart/form-data を読む |
| 847 | [`ndarray`](crates/notes/base.md) | `playground.ndarray` | 多次元の配列 |
| 854 | [`cfb`](crates/notes/media.md) | `playground.cfb` | 複合ファイル(DOC・XLS・MSG・MSI の入れ物)を読み書きする |
| 857 | [`unicode-linebreak`](crates/notes/base.md) | `playground.linebreak` | 行を折ってよい位置(UAX #14) |
| 861 | [`salsa20`](crates/notes/crypto.md) | `playground.salsa20` | Salsa20・XSalsa20 と、NaCl の secretbox |
| 906 | [`unicode-truncate`](crates/notes/base.md) | `playground.truncate` | 表示幅で切る、そろえる |
| 912 | [`http-range-header`](crates/notes/formats.md) | `playground.http_range` | `Range` 見出しを読み、ファイルの大きさに合わせて範囲にする |
| 928 | [`ryu-js`](crates/notes/base.md) | `playground.js_number` | JavaScript と同じ数の書き方 |
| 929 | [`seahash`](crates/notes/base.md) | `playground.seahash` | 速い非暗号ハッシュ |
| 933 | [`cesu8`](crates/notes/web.md) | `playground.cesu8` | CESU-8 と、Java のクラスファイルや JNI が使う変則 UTF-8 |
| 938 | [`data-url`](crates/notes/formats.md) | `playground.data_url` | `data:` URL をブラウザーと同じ規則(WHATWG)で読む |
| 940 | [`resolv-conf`](crates/notes/web.md) | `playground.resolv_conf` | `/etc/resolv.conf` を読む |
| 957 | [`smawk`](crates/notes/base.md) | `playground.smawk` | 全体単調な行列の、各列の最小値の位置を線形時間で求める |
| 967 | [`sketches-ddsketch`](crates/notes/base.md) | `playground.ddsketch` | 少ないメモリで分位数を見積もる |
| 968 | [`unicode-script`](crates/notes/base.md) | `playground.ucd` | 文字の分類・文字体系・識別子に使えるか |
| 970 | [`version-compare`](crates/notes/strings.md) | `playground.version` | 形の決まっていない版番号の比較 |
| 988 | [`unit-prefix`](crates/notes/base.md) | `playground.unit_prefix` | `k`・`Mi` などの接頭辞 |
| 1057 | [`rust-ini`](crates/notes/formats.md) | `playground.ini` | INI ファイル |
| 1058 | [`Inflector`](crates/notes/strings.md) | `playground.inflector` | 英語の複数形・単数形・序数と、表名・クラス名・外部キー名 |
| 1061 | [`rangemap`](crates/notes/data.md) | `playground.rangemap` | 範囲を鍵とする表と集合 |
| 1065 | [`jsonpath-rust`](crates/notes/formats.md) | `playground.jsonpath` | JSONPath(RFC 9535)で、JSON の中から値やその場所を選び出す |
| 1148 | [`hdrhistogram`](crates/notes/data.md) | `playground.hdr` | 広い範囲の値を決まった有効桁数で数えるヒストグラム |
| 1154 | [`ron`](crates/notes/formats.md) | `playground.ron` | Rust のデータの書き方 RON を、名前の付いた値の木として読み書きする |
| 1194 | [`ulid`](crates/notes/crypto.md) | `playground.ulid` | 時刻の順に並ぶ 128 ビットの番号 |
| 1223 | [`blowfish`](crates/notes/crypto.md) | `playground.blowfish` | Blowfish |
| 1237 | [`y4m`](crates/notes/media.md) | `playground.y4m` | 圧縮しない動画(YUV4MPEG2) |
| 1269 | [`deunicode`](crates/notes/strings.md) | `playground.deunicode` | どの文字も、近い読みの ASCII に直す |
| 1295 | [`bech32`](crates/notes/crypto.md) | `playground.bech32` | Bech32・Bech32m と、segwit のアドレス |
| 1298 | [`rstar`](crates/notes/data.md) | `playground.rtree` | R*-tree |
| 1321 | [`json5`](crates/notes/formats.md) | `playground.json5` | 手書き向けの JSON |
| 1339 | [`terminfo`](crates/notes/media.md) | `playground.terminfo` | 端末ごとの能力の表(コンパイル済みの terminfo)を読み、カーソル移動や色の制御文字列に値を入れる |
| 1347 | [`ena`](crates/notes/data.md) | `playground.union_find` | 集合ごとに値を持つ素集合データ構造 |
| 1381 | [`shellexpand`](crates/notes/strings.md) | `playground.shellexpand` | `~`、`$NAME`、`${NAME:-既定}` の展開 |
| 1384 | [`publicsuffix`](crates/notes/web.md) | `playground.public_suffix` | 誰でも登録できるドメインの境目 |
| 1416 | [`cassowary`](crates/notes/data.md) | `playground.cassowary` | 強さの違う一次の制約を解く |
| 1424 | [`handlebars`](crates/notes/strings.md) | `playground.handlebars` | Handlebars のテンプレート |
| 1428 | [`caseless`](crates/notes/strings.md) | `playground.caseless` | Unicode の定義どおりに大文字と小文字を無視して比べる |
| 1429 | [`ecb`](crates/notes/crypto.md) | `playground.cipher` | ブロック暗号のモード |
| 1431 | [`des`](crates/notes/crypto.md) | `playground.des` | DES と 3DES |
| 1446 | [`deltae`](crates/notes/data.md) | `playground.lab` | 2 つの色がどれだけ違って見えるか(CIEDE2000、CIE94、CMC、CIE76)と、L*a*b*・LCh・XYZ の間の変換 |
| 1449 | [`serde_qs`](crates/notes/formats.md) | `playground.nested_query` | `a[b][]=1` のような入れ子のクエリー文字列と `std.json.Value` を行き来する |
| 1465 | [`serde_json_canonicalizer`](crates/notes/formats.md) | `playground.json_canonical` | RFC 8785 の正準形 |
| 1484 | [`ripemd`](crates/notes/crypto.md) | `playground.ripemd` | RIPEMD-160 |
| 1534 | [`num-format`](crates/notes/strings.md) | `playground.num_format` | 542 のロケールの桁区切り |
| 1563 | [`ixdtf`](crates/notes/media.md) | `playground.iso8601` | RFC 9557 の注記(時間帯や暦)が付いた日時を読む |
| 1598 | [`quoted_printable`](crates/notes/crypto.md) | `playground.quoted_printable` | メール本文の符号 |
| 1603 | [`rust-stemmers`](crates/notes/strings.md) | `playground.stemmer` | 語の活用を落として、検索でまとめる形にする(Snowball) |
| 1669 | [`primal-check`](crates/notes/data.md) | `playground.primes` | 64 ビット整数の素数判定(誤りなし)、素因数分解、べき乗の判定 |
| 1679 | [`statrs`](crates/notes/data.md) | `playground.stats` | 正規・ガンマ・ベータ・t・F・二項・ポアソンなど 22 の分布の密度、累積、分位数、平均、分散と、ガンマ・ベータ・誤差関数とその逆関数 |
| 1726 | [`unic-langid`](crates/notes/data.md) | `playground.langid` | `zh-Hant-TW` のような言語タグ(BCP 47)の読み取り、標準の書き方、照合、足りない部分の補完(CLDR 44) |
| 1736 | [`parity-scale-codec`](crates/notes/formats.md) | `playground.scale` | Polkadot の SCALE |
| 1741 | [`bimap`](crates/notes/data.md) | `playground.bimap` | 左右どちらの値からも引ける、一対一の対応表 |
| 1841 | [`aes-gcm-siv`](crates/notes/crypto.md) | `playground.gcm_siv` | nonce を使い回しても壊れにくい認証付き暗号(RFC 8452) |
| 1877 | [`murmur3`](crates/notes/crypto.md) | `playground.murmur3` | MurmurHash3 の 32 ビット版と x64 の 128 ビット版 |
| 1901 | [`ccm`](crates/notes/crypto.md) | `playground.cipher` | 認証付きの CCM |
| 1915 | [`rlp`](crates/notes/formats.md) | `playground.rlp` | Ethereum の RLP |
| 1948 | [`email-encoding`](crates/notes/crypto.md) | `playground.mail_word` | メールの見出しに日本語などを入れる(RFC 2047) |
| 1961 | [`cmac`](crates/notes/crypto.md) | `playground.cipher` | ブロック暗号で作る認証符号 |
| 1993 | [`robust`](crates/notes/data.md) | `playground.robust` | 点の並びの向きや、円・球の内外を、丸めの誤差で間違えずに判定する(Shewchuk の述語) |
| 2024 | [`crypto_secretbox`](crates/notes/crypto.md) | `playground.salsa20` | Salsa20・XSalsa20 と、NaCl の secretbox |
| 2034 | [`bcrypt`](crates/notes/crypto.md) | `playground.blowfish` | パスワードのハッシュ |
| 2116 | [`slug`](crates/notes/strings.md) | `playground.slug` | 題名から URL 用の名前を作る |
| 2128 | [`pretty`](crates/notes/strings.md) | `playground.pretty` | 幅に合わせて改行の位置を選ぶ整形器(Wadler の方式) |
| 2156 | [`unsigned-varint`](crates/notes/crypto.md) | `playground.multibase` | 7 ビットずつの可変長の数 |
| 2172 | [`string-interner`](crates/notes/data.md) | `playground.interner` | 同じ文字列に同じ小さな番号を付ける |
| 2188 | [`spdx`](crates/notes/media.md) | `playground.spdx` | ライセンスの式を読み、手持ちの許可で足りるかを調べる |
| 2208 | [`iso8601`](crates/notes/media.md) | `playground.iso8601` | ISO 8601 の日付(暦・週・通し番号)、時刻、期間を読む |
| 2210 | [`unicode-security`](crates/notes/strings.md) | `playground.security` | 見分けの付かない識別子を探す(UTS #39) |
| 2211 | [`linkify`](crates/notes/strings.md) | `playground.linkify` | 文の中の URL とメールアドレスの範囲 |
| 2225 | [`maxminddb`](crates/notes/media.md) | `playground.maxminddb` | GeoLite2 などの `.mmdb` から、IP アドレスの国や組織を引く |
| 2274 | [`graphql-parser`](crates/notes/web.md) | `playground.graphql` | GraphQL の問い合わせとスキーマの読み書き |
| 2279 | [`pretty-hex`](crates/notes/strings.md) | `playground.pretty_hex` | 番地と文字の付いた 16 進の表示 |
| 2310 | [`priority-queue`](crates/notes/data.md) | `playground.priority_queue` | 待っている項目を鍵で見つけ、優先度を変えたり取り除いたりできる優先度付きキュー |
| 2350 | [`aes-kw`](crates/notes/crypto.md) | `playground.cipher` | 鍵を別の鍵で包む(RFC 3394 と 5649) |
| 2353 | [`bson`](crates/notes/formats.md) | `playground.bson` | MongoDB の文書 |
| 2398 | [`http-auth`](crates/notes/formats.md) | `playground.http_auth` | `WWW-Authenticate` を読み、Basic と Digest(MD5、SHA-256、`-sess`、`auth-int`、`userhash`)の答えを作る |
| 2418 | [`ropey`](crates/notes/data.md) | `playground.rope` | 長い文書の編集に向く文字列 |
| 2420 | [`sfv`](crates/notes/formats.md) | `playground.structured_fields` | 新しい HTTP の見出しに共通の構文(RFC 9651) |
| 2440 | [`roff`](crates/notes/strings.md) | `playground.roff` | man ページの組み立て |
| 2464 | [`wildmatch`](crates/notes/strings.md) | `playground.wildmatch` | `*` と `?` だけの照合 |
| 2471 | [`etagere`](crates/notes/data.md) | `playground.atlas` | 大きな面に小さな長方形を詰める棚式の割り当て |
| 2519 | [`multihash`](crates/notes/crypto.md) | `playground.multibase` | ハッシュの種類と長さを前に付けた形式 |
| 2562 | [`multibase`](crates/notes/crypto.md) | `playground.multibase` | 先頭の 1 文字で基数が分かる符号 |
| 2610 | [`sourcemap`](crates/notes/media.md) | `playground.sourcemap` | 縮めた JavaScript や CSS の位置から元の位置を引く表(ソースマップ)を読み書きする |
| 2611 | [`nanoid`](crates/notes/crypto.md) | `playground.nanoid` | URL に使える短い乱数の番号 |
| 2653 | [`cityhash-rs`](crates/notes/crypto.md) | `playground.cityhash` | CityHash の 128 ビット版 |
| 2659 | [`bip39`](crates/notes/crypto.md) | `playground.bip39` | 乱数を英単語の列にする |
| 2726 | [`z85`](crates/notes/crypto.md) | `playground.z85` | ZeroMQ の Base85 |
| 2763 | [`bm25`](crates/notes/data.md) | `playground.bm25` | 文書を、問い合わせの語との合い具合で並べる(Okapi BM25) |
| 2766 | [`natord`](crates/notes/strings.md) | `playground.natord` | 名前の中の数を値で比べる |
| 2795 | [`unescaper`](crates/notes/strings.md) | `playground.unescaper` | `\n` `\x41` `\u{1f600}` `\101` などを元の文字に戻す |
| 2806 | [`base62`](crates/notes/crypto.md) | `playground.multibase` | 英数字だけで数を短く書く |
| 2834 | [`mailparse`](crates/notes/formats.md) | `playground.mail` | メールのヘッダー、MIME の木、本文、日付、宛先の一覧を読む |
| 2837 | [`cvss`](crates/notes/media.md) | `playground.cvss` | 脆弱性の深刻さ CVSS 2.0・3.0・3.1・4.0 の記法を読み、点数を出す |
| 2843 | [`cfb-mode`](crates/notes/crypto.md) | `playground.cipher` | ブロック暗号のモード |
| 2862 | [`json-strip-comments`](crates/notes/formats.md) | `playground.json_comments` | 設定ファイルの JSON から、注釈と末尾のコンマを空白に置き換えて消す |
| 2872 | [`twofish`](crates/notes/crypto.md) | `playground.twofish` | Twofish |
| 2882 | [`totp-rs`](crates/notes/crypto.md) | `playground.otp` | 認証アプリの 6 桁の番号(HOTP と TOTP) |
| 2889 | [`ogg`](crates/notes/media.md) | `playground.ogg` | Ogg の入れ物 |

## Blood にあるので移植しなかった crate

| crate | Blood での場所 |
| --- | --- |
| `serde`、`serde_json`、`toml`、`csv`、`ciborium`、`rmp`、`quick-xml`、`serde_yaml`、`prost` | `std.json`、`pkg/toml`、`pkg/csv`、`pkg/cbor`、`pkg/msgpack`、`pkg/xml`、`pkg/yaml`、`pkg/proto` |
| `arrow`、`parquet`、`flatbuffers` | `pkg/arrow`、`pkg/parquet`。FlatBuffers はこのリポジトリの [`flatbuffers`](flatbuffers.blood) |
| `flate2`、`zstd`、`brotli`、`lz4_flex`、`xz2`、`snap`、`tar`、`zip` | `std.compress`、`pkg/brotli`、`pkg/lz4`、`pkg/xz`、`pkg/snappy`、`pkg/tar`、`pkg/zip` |
| `sha1`、`sha2`、`sha3`、`md-5`、`blake2`、`blake3`、`hmac`、`hkdf`、`pbkdf2`、`argon2`、`scrypt`、`aes-gcm`、`chacha20poly1305`、`ed25519-dalek`、`x25519-dalek` | `std.crypto`、`std.hash` |
| `siphasher`、`twox-hash`、`crc32fast`、`fnv`、`ahash`、`rapidhash` | `std.hash`、`std.crypto` |
| `base64`、`hex`、`data-encoding`、`percent-encoding`、`url`、`idna`、`uuid`、`mime`、`mime_guess`、`infer` | `std.enc`、`std.url`、`std.uuid`、`std.mime` |
| `regex`、`fancy-regex`、`aho-corasick`、`memchr`、`bstr`、`unicode-width` | `pkg/regex`、`std.bytes`、`std.text`、`std.unicode` |
| `indexmap`、`linked-hash-map`、`bitflags`、`fixedbitset`、`bit-set`、`slab`、`slotmap`、`bumpalo`、`petgraph`、`lru`、`moka` | `std.map`、`std.bit`、`std.slot_map`、`std.arena`、`pkg/graph`、`pkg/cache` |
| `num-bigint`、`num-rational`、`fraction`、`rust_decimal`、`bigdecimal`、`glam`、`euclid`、`matrixmultiply`、`ordered-float` | `std.bigint`、`pkg/rational`、`pkg/decimal`、`pkg/math`、`pkg/blas`。小数の並べ替えは `std.slice.sort_f64` |
| `chrono`、`time`、`jiff`、`chrono-tz`、`cron` | `std.time`、`pkg/time`、`pkg/schedule` |
| `http`、`httparse`、`hyper`、`h2`、`axum`、`matchit`、`cookie`、`httpdate`、`reqwest`、`tungstenite`、`rustls`、`jsonwebtoken`、`tonic` | `pkg/http`、`std.ws`、`pkg/tls`、`pkg/jwt`、`pkg/grpc` |
| `clap`、`getopts`、`pico-args`、`dotenvy`、`tracing`、`env_logger`、`opentelemetry`、`prometheus` | `std.cli`、`pkg/config`、`std.log`、`pkg/log`、`pkg/otel`、`pkg/metrics` |
| `globset`、`ignore`、`walkdir`、`similar`、`diffy`、`semver`、`ipnet`、`notify` | `pkg/walk`、`pkg/diff`、`pkg/semver`、`pkg/trie`、`pkg/watch` |
| `png`、`gif`、`image`、`image-webp`、`zune-jpeg`、`imagesize`、`qoi`、`hound`、`usvg`、`resvg` | `pkg/image`、`pkg/audio`、`pkg/svg` |
| `pulldown-cmark`、`pest`、`logos`、`crossterm`、`termcolor`、`yansi`、`vte`、`ratatui` | `pkg/md`、`pkg/grammar`、`pkg/terminal`、`pkg/ansi`、`pkg/vt`、`pkg/tui` |
| `rusqlite`、`tokio-postgres`、`sqlx`、`redis` | `pkg/bsqlite`、`pkg/pg`、`pkg/sql`、`pkg/redis` |
| `gimli`、`object`、`addr2line` | `pkg/binfmt`(ELF と DWARF の行番号だけ) |
| `rayon`、`crossbeam`、`parking_lot`、`proptest`、`criterion`、`insta` | `std.tasks`、`std.sync`、`std.draw`、`blood test` と `blood bench` |

## まだない crate

移植できそうで、手を付けていないもの。

| 順位 | crate | できること |
| ---: | --- | --- |
| 466、507、522、738 | `p256`、`x509-parser`、`rsa`、`p384` | 楕円曲線と RSA の鍵、証明書の中身。`pkg/tls` にあるのは、TLS に要る検証と署名だけ |
| 491 | `moxcms` | ICC プロファイルによる色の変換 |
| 753、768、1506 | `read-fonts`、`skrifa`、`rustybuzz` | フォントの輪郭の調整と、字形の組み合わせ |
| 882 | `hickory-proto` | DNS のメッセージ |
| 963 | `cpp_demangle` | C++ のシンボル名 |
| 1163 | `urlpattern` | URL の型との照合 |
| 1197 | `ico` | Windows のアイコン |
| 1404 | `deflate64` | 窓が 64 KiB の Deflate |
| 1642 | `tabled` | 文字で描く表 |
| 1819 | `tiktoken-rs` | OpenAI のトークン分割 |
| 1940、2828 | `calamine`、`rust_xlsxwriter` | Excel のファイル |
| 1953、1967 | `fluent-langneg`、`intl_pluralrules` | 言語の選択と、数の単複 |
| 2248、2454、2498 | `lyon_geom`、`geographiclib-rs`、`geo` | 曲線、測地線、地図の図形 |
| 2314 | `kamadak-exif` | 写真の Exif |
| 2686 | `sqlformat` | SQL の整形 |
| 2805 | `qrcodegen` | QR コードの生成 |

## 元の crate と比べる

```sh
just crates-test                     # Blood のテスト、文書の例、元の crate との照合
python3 tests/crates/check.py html   # 選んだものだけ照合する
just crates-tables                   # *_data.blood を作り直す
```

照合では、[入力の生成](tests/crates/check.py) を Python で行い、同じ入力を [元の crate を呼ぶプログラム](tests/crates/src/main.rs) と [Blood 版を呼ぶプログラム](crates/oracle.blood) に与え、出力を比べる。入力は約 137 万件。乱数の種は決まっているので、いつも同じ入力になる。Rust と Python 3 が必要。

約 4 万件は、出力の文字は違うが同じと見なしている。小数の計算では最後の数桁の違いを許す。元の crate に誤りがあるとき、または仕様と違うときは、仕様に合わせ、文書の「違い」に書いた。その部分は照合から外すか、元の側の出力を直してから比べている。

文字の分類や文字コードの表は `*_data.blood` に入っている。[版を固定した crate の表](tests/crates/Cargo.toml) から作ったもので、手では直さない。

## ライセンス

移植したファイルには、元の crate のライセンスが及ぶ。[crate ごとのライセンスと著作権表示](licenses/crates.md) を参照。`css.blood`・`selectors.blood`・`priority_queue.blood` は [MPL-2.0](licenses/MPL-2.0.txt)。
