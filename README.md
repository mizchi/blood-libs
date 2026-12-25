# Blood Playground

[Blood](https://blood-lang.org/) 0.0.22 を使った CLI とライブラリの実験集。ブラウザで動く WAL のモデル検査器もある。

[Blood で速くする方法](PERFORMANCE.md) に、どこを測り、どの処理をループの外に出し、いつ `@inline(always)` を試すかをまとめた。

## MoonBit から移植したライブラリ

[`ripple`、`pixelmatch`、`image` の PNG 処理、`parquet` の使い方と対応範囲](PORTS.md) に、Blood の API と元実装との比較手順をまとめた。

```sh
just ripple           # 入力を 7 回更新し、クエリの結果と累積実行回数を表示
just pixelmatch       # 2 画素を比較するデモ
just png count a.png b.png       # PNG 2 枚の差分画素数
just png diff a.png b.png > diff.png
just png diff a.png b.png --fast > fast.png  # 速度優先の可逆圧縮
just png-test          # MoonBit、libpng との相互運用テスト
just png-bench         # PNG 読み書きとフィルタの計測
just ports-bench      # pixelmatch の SIMD と並列化、ripple と parquet の計測
just ports-bench --moonbit  # MoonBit ネイティブ版と同じ入力で比較
just ports-bench --moonbit-byte  # pixelmatch の Int32 版・Byte 版と Blood 版を比較
sample=$(mktemp)
just parquet encode examples/columns.json > "$sample"
just parquet "$sample" amount id  # NULL を含む整数列を指定順に読み出す
just ports-test       # 3 ライブラリのテストと MoonBit 版との照合
```

[計測条件と結果](bench/PORTS.md) に、画像の差分密度、アンチエイリアス判定、スレッド数による速度差をまとめた。

## Wasm ランタイム

WebAssembly のモジュールとコンポーネントをネイティブの実行ファイルにして動かす。初回は機械語へ直接変換してすぐに始め、次からは C を経て Clang で最適化した版を使う。Component Model の `async` と WASI 0.3（`cli`、`clocks`、`random`、`filesystem`）に対応する。

```sh
just wasm-rt run --dir . app.wasm one two   # 実行
just wasm-rt compile app.wasm app           # 単体の実行ファイルにする
just wasm-rt-test                           # 公式の仕様テストと WASI のテスト
just wasm-rt-bench                          # PATH にある他のランタイムと比較
just wasm-rt-bench-async                    # 非同期の呼び出しとストリームを Wasmtime と比較
```

[対応範囲としくみ](WASM.md) と [計測結果](bench/WASM.md) を分けて書いた。

## crates.io の上位 crate を移植したライブラリ

Blood の標準ライブラリーにも公式パッケージにもない 156 個を、上位 3000 位までから選んで移植した。暗号、文字コード、HTML と CSS、データ形式、画像やフォントなどがある。[移植した crate の一覧](CRATES.md) から、使い方と元の crate との違いをたどれる。

```blood
let page = playground.html.parse("<ul><li>1<li class=x>2</ul>")
let found = playground.selectors.select(playground.selectors.parse("li.x")?, page, page.root() ?? 0)
page.text(found[0]) // "2"
```

```sh
just crates-test                     # テスト、文書の例、元の crate との照合
python3 tests/crates/check.py html   # 選んだものだけ照合する
just crates-tables                   # 文字の表などの *_data.blood を作り直す
```

## SQLite を Blood で書き直す

[対応範囲、本家との照合結果、互換を直す手順](SQLITE.md)。SQLite 3.55.0 と同じファイルを読み書きし、同じ SQL に同じ値・列名・エラーを返すことを目標にする。

```sh
just sqlite :memory: "SELECT sqlite_version(), json('{ \"a\": 1 }')"
just sqlite demo.db "CREATE TABLE t(id INTEGER PRIMARY KEY, name); INSERT INTO t(name) VALUES('りんご')"
just sqlite --header demo.db "SELECT * FROM t"
just sqlite demo.db < script.sql   # SQL を標準入力から読む
just sqlite-test                   # 本家との差分テスト
just sqlite-audit                  # 未対応の機能を含めた監査
just sqlite-bench                  # 本家との速度比較
```

## FlatBuffers で KV スナップショットを読み書きする

```sh
just flat                                      # メモリ上で書いて読み戻す
just flat-derive                               # Entry と Snapshot の生成コードを表示
just flat schema                               # 生成した .fbs を標準出力に表示
just flat-schema                               # examples/snapshot.fbs を更新
just flat-test                                 # 生成物の一致と flatc との相互運用を確認
just flat-bench                                # Blood の JSON、FlatBuffers、公式 C++ 版を実測
just flat encode examples/snapshot.json > demo.bkvs
just flat get demo.bkvs 言語                    # 日本語 🩸
just flat decode demo.bkvs                     # 全件を JSON で表示
just flat export playground.wal > export.bkvs  # 既存の WAL から最新の値を取り出す
just flat get-sorted export.bkvs name 言語      # 整列を一度検査し、指定順に二分探索
```

[スキーマ](examples/snapshot.fbs) は識別子が `BKVS` で、`Snapshot` に 64 ビットの `revision` と `Entry` のベクタを持つ。各 `Entry` の `key` と `value` は必須の UTF-8 文字列。空文字列も使える。`encode` と `export` はバイナリを標準出力に書く。出力先には入力と異なるファイルを使う。

[ベンチマークの結果と再現手順](bench/README.md) に、書き込み・全件復元・先頭と末尾の検索・出力サイズをまとめた。

### 構造体から .fbs と読み書きを生成する

[`Entry` と `Snapshot`](flat_snapshot.blood) がスキーマの定義元。`@derive` を付けると、[Blood で書いた deriver](flat_derive.blood) がコンパイル時に型と既定値を読み、`read_table`、`write_table` と同じ情報から [.fbs の文字列](flat_schema.blood) を生成する。

```blood
@derive(playground.flatbuffers.FlatBuffers, std.Json, Eq)
@std.Json(deny_unknown_fields)
@playground.flatbuffers.FlatBuffers(fbs_namespace: "Playground.KV", identifier: "BKVS", extension: "bkvs")
pub struct Snapshot {
    pub revision: u64 = 0
    pub entries: Vec<Entry>
}
```

ルート型を指定すると、その型が参照するテーブルも 1 回ずつ出力される。名前空間、4 バイトの識別子、拡張子はルート型の属性を使う。`Snapshot` のバイナリ読み書きも同じ属性から識別子を取得する。

```blood
let fbs = playground.flatbuffers.FlatBuffers.schema<Snapshot>()
let id = playground.flatbuffers.FlatBuffers.file_identifier<Snapshot>()
let bytes = playground.flatbuffers.encode(value, id)?
let restored = playground.flatbuffers.decode<Snapshot>(bytes.view_of(), id)?
```

| Blood のフィールド | .fbs の対応 | 読み書きの規則 |
|---|---|---|
| `u64` | `ulong` | 整数リテラルの既定値を利用。未指定なら 0。既定値と等しい値は書き込まない |
| `str` | `string (required)` | 必須。空文字列も保存する |
| `Vec<T>` | `[T] (required)` | 必須。要素の型にも `FlatBuffers` が必要 |

型を変更したら `just flat-schema` で [配布用スキーマ](examples/snapshot.fbs) を再生成する。生成には Blood だけを使う。`just flat-test` は保存済みのファイルと生成結果が違えば失敗し、一致したら生成結果を `flatc` に渡す。

フィールド番号は宣言順で 0 から始まる。[スキーマの変更規則](https://flatbuffers.dev/evolution/) に沿って、既存フィールドの位置を変えずに末尾へ `epoch: u64 = 7` を追加する例を [テスト](flat_snapshot_tests.blood) に入れた。新しい型で旧データを読むと `epoch` は 7 になる。旧型で新しいデータを読むと追加フィールドを読み飛ばす。

### コンパイル時のレイアウト特殊化

[`emit_header`](flat_derive.blood) がフィールドの型から vtable の長さ、本体の固定部分の長さ、各参照の位置を計算し、リトルエンディアンの 64 ビット定数と末尾の 32 ビット定数にまとめる。`Entry` の場合は 16 ビットの値 `[8, 12, 4, 8]` が 1 個の定数になり、ベクタの先頭要素でだけ書き込む。`just flat-derive` で展開結果を確認できる。

[`Snapshot` の書き込み](flat_writer.blood) では、既定値で省略できる `revision` の位置を最初は 0 とし、値がある場合にだけ本体のサイズとフィールド位置を補う。文字列などの相対オフセットは子要素の位置が決まった時点で埋める。[読み込み処理](flatbuffers.blood) は [FlatBuffers のバイナリ形式](https://flatbuffers.dev/internals/) に従い、入力の vtable から位置を調べる。

### バッファから直接値を読む

キー検索用の `SnapshotView` は手書きで、必要な範囲だけを借りる。

```blood
let view = playground.snapshot.open(bytes.view_of())?
let value = view.lookup("言語")?  // Option<[u8]>。元のバッファを借りる
```

`get` はファイルを一度メモリに読み込み、先頭からキーを調べ、最初に一致した値だけを読む。到達したフィールドの境界や UTF-8 を検査する。全件を検査して復元するには `decode` を使う。[テスト](flat_snapshot_tests.blood) では 64 KiB の値を探す `open` と `lookup` に、ヒープ確保とバッファコピーの上限をそれぞれ 0 回とする `@budget` を付けている。

### ソート済みキーを二分探索する

```blood
let sorted = playground.snapshot.open(bytes.view_of())?.sorted()?
let name = sorted.lookup("name")?
let language = sorted.lookup("言語")?
```

[`sorted()`](flat_snapshot.blood) は全キーの参照先・長さ・終端・UTF-8 と、バイト順の整列を一度確認する。降順になった箇所で `NotSorted { index }` を返す。全行でキーの位置が共通なら、その相対位置をビューに保存する。行ごとに違う場合は各行の vtable を参照する。

`SortedSnapshotView` は同じ不変バッファを借り続けるため、検索時にキーの形式を再検査せず、O(log n) 回の比較で探せる。重複時は先頭の値を返す。値の検査は一致した要素だけに行う。初回の全キー検査とビュー再利用時の時間は [ベンチマーク](bench/README.md) で分けて測っている。

`get-sorted FILE KEY...` は 1 回の起動で整列を 1 回検査し、キーの指定順に値を改行区切りで出力する。見つからないキーで終了コード 1、未整列や不正な入力で 2 を返す。単発の読み取りや、入力の並びを保存する `encode` の結果には従来の `get` も使える。

`export` は書き込みを終えた WAL のコピーをメモリ上で復旧し、削除済みのキーを除いてキーのバイト順に出力する。元のファイルはロックも変更もしない。WAL にはリビジョン番号がないため、`revision` は既定値の 0 を使う。

`just flat-test` は Blood のテストと [公式コンパイラとの相互運用テスト](tests/flat_interop.py) を実行する。後者には Python 3 と [flatc](https://flatbuffers.dev/flatc/) が必要。macOS では `brew install flatbuffers` で導入できる。`FLATC`、`PATH`、`.blood/tools/flatc` の順に探す。通常の読み書きは Blood だけで動く。

## WAL の差分で 3 つの言語機能を試す

```sh
just kv-diff                         # メモリ上のサンプルを比較
just kv-diff before.wal after.wal    # 保存済みの WAL を比較
just kv-derive                       # コンパイラが生成した render を表示
just kv-linear                       # 一時パッケージで 3 件のコンパイルエラーを確認
```

サンプルでは `message` を上書きし、`tmp` を削除して `language` を追加した後にコンパクションする。出力は変更のあったキーだけで、各行のキーはソートされる。

```text
added (1) ["language"]
changed (1) ["message"]
removed (1) ["tmp"]
```

比較には書き込みが完了した 2 ファイルを使う。読み取り時に元ファイルをロックしない。それぞれをメモリに読み込み、タスクごとの `MemFs` で復旧するため、書きかけの末尾が見つかっても元ファイルは変わらない。片方が読めない場合や破損が見つかった場合は、差分を出さずにファイル名とエラーを標準エラーに出力する。

### Linear Types

[Store](kv.blood) は `linear struct` で、所有者は終了までにちょうど 1 回、値を消費する。[snapshot_from_wal](kv.blood) は `Store.open` の直後に `defer db.close()` を登録する。`close(move db)` が所有権を受け取るので、もう一度閉じようとするとコンパイルエラーになる。

[失敗例](examples/linear.blood.fail) では閉じ忘れが `linear_not_consumed`、二重クローズが `use_after_move` になる。`fork` の戻り値も linear なので、受け取ったまま放置すると拒否される。`just kv-linear` はこの 3 件が揃った場合に成功する。実行には Python 3 を使う。

### Metaprogramming

[KeyGroups](kv_diff.blood) は自作のトレイト。`@derive(KeyGroups)` を付けると、コンパイル時に Blood で書いた `derive_key_groups` が `Diff` のフィールドを読み、各フィールドに対する `print_group` 呼び出しを生成する。`Diff` のフィールド順を変えて `just kv-derive` を実行すると、生成される呼び出しの順番も変わる。

### Structured Concurrency

```blood
let (left, right) = all { load(before)?, load(after)? }
compare(left, right)
```

[diff_wals](kv_diff.blood) は `PoolTasks` で両方の読み込みと復旧を並行に実行する。戻り値の順番は記述順。片方が失敗すると、もう片方にキャンセルを要求し、終了を待ってからエラーを伝える。`all` を抜けた後に子タスクは残らない。

## ブラウザで WAL の復旧を比較する

```sh
just model-web          # ビルドして http://127.0.0.1:8765/ で起動
just model-web 9000     # 別のポートを使う場合
```

最初は同期を省いたモデルの反例を表示する。「再生」で初期状態から 5 手を追える。「同期あり」に切り替えると、同じ手順で親ディレクトリを同期した場合と比較できる。手順の途中でも切り替えられる。

| 親ディレクトリの同期 | 検査結果 | 記録された状態と遷移 | 最後に成功した値 | 電源断後 |
|---|---|---|---|---|
| なし（意図的な変更） | Violated、最短の反例で停止 | 24 状態・84 遷移 | new | old |
| あり（現行手順） | Proved、有限モデルの探索完了 | 12 状態・42 遷移 | new | new |

「全状態」でノードを選ぶと、値とその状態からの遷移を調べられる。番号は各探索で発見した順番。同じ状態を再訪すると同じ番号になる。矢印キーで前後に移動できる。

[ブラウザ版の入口](kv_checker.blood) はテストと同じ [1 キーの状態機械](kv_protocol.blood) を Blood の `verify` で探索し、判定・状態・遷移・経路を JSON で返す。[画面](web/app.js) は結果を描画する。実際のストアの検査は `just kv-model` で行う。

ブラウザ版のビルドには WebAssembly 対応の Clang と `wasm-ld`、ローカル配信には Python 3 を使う。`just model-wasm` は `wasm32-unknown-unknown` 向けの `web/checker.wasm` だけを生成する。画面は `web/` 内の静的ファイルで動く。

ブラウザテストには Node.js 24 以降、pnpm、Playwright と `wasm-tools` を使う。Blood のソース探索と pnpm のシンボリックリンクが干渉しないよう、テスト環境は `.e2e/` に分けている。

```sh
pnpm --dir .e2e install --frozen-lockfile
pnpm --dir .e2e exec playwright install chromium
just model-test
```

## WAL 付き KV ストア

キーも値も UTF-8 文字列。次のコマンドはそれぞれ別プロセスで動く。起動するたびに `playground.wal` を先頭から再生して、キーごとの最新値とレコードのサイズを復元する。

```sh
just kv put name mizchi
just kv get name                 # mizchi
just kv put name 'Blood KV'      # 同じキーを更新
just kv list                     # {"name":"Blood KV"}
just kv delete name
just kv list                     # {}
just kv --db demo.wal put x 42   # 保存先を指定
just kv --db demo.wal get x      # 42
```

`get` でキーがなければ終了コードは 1。空文字列は値として保存できる。`delete` は存在しないキーにも使える。引数の誤り、ロック競合、I/O エラー、ログ破損では CLI は 2 を返す。

### WebAssembly で実行する

```sh
just wasm-demo    # dist/kv.wasm をビルドし、Wasmtime で examples/kv.json を実行
just wasm-test    # Wasm の検証、ネイティブ版との出力比較、WAL の読み込み
just wasm         # ビルドだけ
```

ターゲットは `wasm32-wasip1`（WASI Preview 1）。ビルドには WebAssembly 対応の Clang と `wasm-ld`、実行には Wasmtime、検証には `wasm-tools` を使う。macOS では Homebrew LLVM と LLD を探し、`wasm-ld` がなければ rustup の stable に含まれるものも探す。`BLOOD_CC` と `BLOOD_WASM_LD` で指定することもできる。

[Blood 0.0.22 の WASI 対応](https://github.com/anomalyco/blood/blob/v0.0.22/docs/guide/ffi.md#webassembly) は標準入出力に限られる。[Wasm 版の入口](kv_wasm.blood) では `MemFs` を使い、ネイティブ版と同じ KV ストアを動かす。入力は標準入力から EOF までまとめて読む。

- [JSON のコマンド配列](examples/kv.json) を渡すと、同じメモリ上の WAL で順に実行する。各コマンドは CLI の引数を文字列で並べた配列。最初のエラーで停止する。`--db` のパスもメモリ内にあり、終了すると消える。
- ネイティブ版で作成した WAL を渡すと、コピーを復元して最新のキーと値を JSON で出力する。元のファイルは変更しない。

```sh
echo '[["put","x","42"],["get","x"]]' | wasmtime dist/kv.wasm
just kv --db demo.wal put x 42
wasmtime dist/kv.wasm < demo.wal    # {"x":"42"}
```

### コンパクション

`put` と `delete` の確定後、次の両方を満たすと自動で WAL を書き直し、現在のキーごとに最新の `Put` だけを残す。

- 上書き・削除された `Put` と `Delete` レコードの合計が **64 KiB 以上**
- それらが全レコードの合計バイト数の **50% 以上**（ファイル先頭の 8 バイトを除く）

判定は書き込みごとに行い、条件を満たした書き込みは整理の完了を待つ。`get` と `list` では自動実行しない。`--compact-bytes N` でそのコマンドの最低バイト数を変更できる。0 は自動実行を無効にする。手動の `compact` はどちらの条件にも関係なく実行できる。

```sh
just kv --db auto.wal put x old
just kv --db auto.wal --compact-bytes 1 put x new  # 同じ長さの値で上書きすると不要分がちょうど半分
just kv --db auto.wal get x                        # new
just kv --db demo.wal --compact-bytes 0 put x 43
just kv --db demo.wal compact    # キー数と処理前後のバイト数を表示
just kv --db demo.wal get x      # 43
```

自動コンパクションだけが失敗した場合、更新は確定済みなので CLI は標準出力に `OK`、標準エラーに警告を出し、終了コード 0 を返す。次に条件を満たす書き込みで再試行する。Blood のコードからは `Store.open(path, 1024)` のように最低バイト数を指定し、`db.last_auto_compaction()` で直前の書き込みに伴う整理の結果を確認できる。

[Store.compact](kv_compact.blood) は同じディレクトリに新しい WAL を作り、同期後に `rename` で一括置換する。処理中は新旧のファイルを排他ロックし、置換後は新しいファイルにロックを引き継ぐ。そのまま同じ `Store` で追記できる。

新しい WAL を置く空き容量が必要。置換前に書き出しが失敗すれば元の WAL が残る。置換後に親ディレクトリの同期が失敗した場合は、再オープンするまで追記と再コンパクションを拒否する。複数のハードリンクを持つ WAL は、リンクごとに内容が分かれてしまうため対象外。

### ディスクに書いてからメモリを更新する

1. [Store.open](kv.blood) は WAL を排他ロックし、確定済みのレコードを順に `apply` する。読み取りコマンドでもファイルの作成や末尾の修復が起こり得る。
2. `Store.write` はログ末尾の 1 バイトを空けて本体を書き、`Fs.sync(fd, .Stable)` で同期する。空けた部分はゼロとして読める。
3. その 1 バイトに確定印 `!` を書き、もう一度同期してから `apply` でメモリに反映する。CLI はここまで成功すると `OK` を返す。

[WAL の読み書き](kv_wal.blood) ではファイル先頭に `BKV-WAL1` を置く。各レコードは確定印、16 バイトのヘッダー、`@derive(std.Json)` が生成する更新内容の JSON からなる。ヘッダーの各整数はリトルエンディアンの u32。

```text
! | BKV1 | JSON の長さ | JSON の CRC32 | ヘッダー先頭 12 バイトの CRC32 | JSON
```

未確定の末尾や途中で切れた最終レコードは、直前の境界まで切り詰める。確定済みの完全なレコードで CRC が合わない場合は、ファイルを変更せずに停止する。確定印の同期中にエラーが起きると、新旧どちらの値が残ったかは再オープンまでわからない。書き込み失敗後の同じ `Store` への追記は禁止している。

### 復旧を試す

```sh
just kv-crash                       # 6 種類の障害シナリオを各 256 シードで実行し、置換中の中断も検査
blood test kv_tests.blood           # 末尾切断、破損、排他制御など
blood test kv_compact_tests.blood   # コンパクション後の追記、容量不足など
blood test kv_auto_tests.blood      # 自動実行の境界、失敗後の再試行など
```

[テスト](kv_tests.blood) では `provide` でファイルシステムを `MemFs` や `SimFs` に差し替える。`SimDisk` では書き込みや同期が失敗するタイミングを指定し、電源断後の値を検証する。手元の WAL には触れない。

[コンパクションのテスト](kv_compact_tests.blood) では `sim_fs_cut_sweep` を使い、各ファイル操作の前後で電源断を再現する。復旧後にキーと値が変わらず、WAL の末尾を修復せずに読めることを検査する。

学習用の単一プロセス向けストア。1 更新の JSON は最大 16 MiB。起動時に WAL 全体を読み込む。値は平文で記録される。コンパクションは古いデータの安全な消去を保証しない。

### モデル検査で同期漏れを見つける

```sh
just kv-model
```

Blood の [verify](https://github.com/anomalyco/blood/tree/v0.0.22/pkg/verify) を使う。次の 4 件は `just test` でも実行する。

1. [親ディレクトリの同期](kv_protocol_tests.blood) を 1 キーの状態機械にする。書き込み成功を 1 手として扱い、置換前後の電源断、同期失敗、再オープンを含む 12 状態・42 遷移を探索する。復旧した値が最後に成功した更新と一致することを検査する。削除も更新に含める。
2. 同期を省くようにモデルだけを変更し、下の最短の反例が出ることを検査する。続けて同じ操作列を現行の `Store` で実行し、`SimDisk` で電源断を起こして `new` が残ることを確かめる。
3. [2 キーの参照モデル](kv_model_tests.blood) では `x` と `y` をともに `old` で初期化する。各キーの値は `old`、`new`、削除済みの 3 通り。手動コンパクション直後かどうかも区別し、3 × 3 × 2 = 18 状態を作る。各状態から 6 通りの更新と手動コンパクションを試す。
4. [ブラウザに返す結果](kv_checker.blood) で、同期の有無を切り替えても操作列が一致し、電源断後の値だけが想定どおり変わることを確認する。

```text
x = old
→ 一時 WAL を同期 → rename → 親ディレクトリを同期せずに compact が成功を返す
→ 同じ Store で x = new を確定 → 電源断で旧 WAL に戻る
→ x = old （確定した更新が消えた）
```

`try_conform` は各状態までの最短経路に次の 1 手を加え、実装で再生する。途中で開き直すと `Store.open` が親ディレクトリを同期してしまうため、操作列ごとに新しい `SimDisk` と 1 つの `Store` を使う。電源断前と再オープン後の両方で 2 キーの値を照合する。126 遷移を自動コンパクションのしきい値 0（無効）と 1 バイト、電源断シード 0 と 1 で検査する。

全探索の対象はこの有限モデル。実装のすべての操作履歴や書き込み途中の破損は網羅しない。中断位置を変えるテストは `just kv-crash` で実行する。

## タスクの依存関係から完了時刻を求める

```sh
just plan                      # 同梱のビルド例
just plan examples/build.json  # ファイルを指定して実行
just test                      # 全 CLI のテスト
just check                     # 型検査と lint
```

[examples/build.json](examples/build.json) に、タスク名 `name`、所要秒数 `seconds`（正の整数）、先に完了する必要があるタスク名の配列 `deps` を書く。`deps` を省くと時刻 0 から始められる。行の順序は自由。

```text
直列 23秒 → 並列 13秒（10秒短縮）
1マス = 1秒

 0– 5秒 │█████        │ assets
 0– 2秒 │██           │ schema
 2– 8秒 │  ██████     │ compile
 2– 5秒 │  ███        │ lint
 8–10秒 │        ██   │ bundle
 8–12秒 │        ████ │ test
12–13秒 │            █│ package

クリティカルパス  schema → compile → test → package
```

並列数に上限がなく、タスクの起動に時間がかからないと仮定して計算する。タスク自体は実行しない。最も時間がかかる経路が複数ある場合は、そのうち 1 つを表示する。

### 手を動かす

1. `assets` の `seconds` を 5 から 12 に変えて `just plan` を実行する。`bundle` の開始が 8 秒から 12 秒にずれ、全体は 15 秒になる。新しいクリティカルパスは `assets → bundle → package`。
2. `schema` に `"deps": ["package"]` を追加してみる。循環に巻き込まれて開始できないタスクが表示される。
3. [plan_tests.blood](plan_tests.blood) の最後にあるプロパティテストを `blood test -k 'parallel branches' --seeds 256` で実行する。2 本の枝の所要時間を変えながら、並列部分の所要時間が長い方に一致することを確かめる。

### コードを読む順番

- [plan.blood](plan.blood) の `Task` と `Plan` が入出力の型。`graph` は名前を添字に変換し、各タスクの完了を待つタスクを登録する。
- 同じファイルの `schedule` は、待ち件数が 0 になった順に開始時刻を確定する。`previous` を逆にたどるとクリティカルパスがわかる。
- [plan_cli.blood](plan_cli.blood) の `main` がファイルを読み、`@derive(std.Json)` で生成された処理で JSON を `Vec<Task>` に変換する。計算結果は `render` が横棒にする。

## 月を四半期に変換する

コードとテストは [main.blood](main.blood) にある。

```sh
just run       # 4月 → Q2
just run 12    # 12月 → Q4
just test
just check
```

Blood の CLI で直接実行するには `blood run -- 12` を使う。

### 試してみる

1. `just run 13` を実行する。実行時に `Month.check(13)` が `.None` を返し、エラーメッセージが出る。
2. テストの `quarter(3)` を `quarter(13)` に書き換えて `blood check` を実行する。定数ならコンパイル時に範囲外だとわかる。確認後は `3` に戻す。
3. `print the quarter` テストの `push_arg("12")` を `push_arg("7")` に変えて `just test` を実行する。`provide` で差し替えた標準出力と期待値の差を確認し、期待値を `7月 → Q3` に合わせてみる。

`blood guide language` で型と構文、`blood guide effects` で `needs` と `provide` の解説を読める。
