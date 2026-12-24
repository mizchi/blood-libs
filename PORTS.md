# MoonBit のライブラリを Blood で試す

4 つとも Blood 0.0.22 で動く。実行時に MoonBit、libpng、DuckDB は不要。元のパッケージとの比較にだけ使う。

## ripple で再計算の範囲を見る

`just ripple` は入力を 7 回更新する。[デモ](ripple_demo.blood) は左右の入力から片方を選び（Pick）、10 で割って整数にし（Decade）、10 倍する（Total）。CSV の先頭列が結果で、残りは各クエリの累積実行回数。

```csv
value,pick,decade,total
10,1,1,1
10,1,1,1
10,2,2,1
20,3,3,2
20,4,4,2
20,4,4,2
30,5,5,3
```

3 回目は左の入力を 10 から 11 に変える。Decade は再計算しても値が 1 のままなので、Total の実行回数は増えない。5 回目で参照先を右に切り替えると、6 回目で左を更新してもクエリは一つも走らない。

[`playground.ripple`](ripple.blood) の `Database<K, V>` ではキー型に `Query<V>` を実装する。`set` で入力を更新し、`fetch` で結果を取得する。`compute` の中で呼んだ `get` と `fetch` が次回の検証対象になる。クエリの値は読み取った入力と子クエリだけで決める。計算中の書き込みは `WriteDuringQuery`、循環参照は `Cycle` を返す。

1 つの DB で扱うキー型と値型はそれぞれ 1 種類。元実装にある循環時の代替値、値のインターン、診断の集約、durability による検証の省略は未移植。

## pixelmatch で RGBA8 を比較する

```sh
just pixelmatch
just pixelmatch 640 480 a.rgba b.rgba
BLOOD_THREADS=4 just pixelmatch 640 480 a.rgba b.rgba
just pixelmatch 640 480 a.rgba b.rgba '{"threshold":0.05,"include_aa":true}' --diff > diff.rgba
```

ファイルは左上から行順に R、G、B、A を各 1 バイトで並べる。入力は幅 × 高さ × 4 バイト。通常は差分画素数を出力し、`--diff` を付けると同じ寸法の生 RGBA8 を出力する。PNG の読み書き、位置ずれの補正、差分領域のレポートは含まない。

[`playground.pixelmatch`](pixelmatch.blood) の `Image.new` は入力を借用する。`count` は一致する行を飛ばし、差分画像のメモリを確保しない。`diff` は差分画素数、除外したアンチエイリアス画素数、出力バイト列を返す。既定のしきい値は 0.1。アンチエイリアスは黄色、差分は赤で表示する。`diff_mask` を有効にすると差分以外が透明になる。

`count` と `diff` は単一スレッドで [SIMD](pixelmatch_simd.blood) を使う。[`count_parallel` と `diff_parallel`](pixelmatch_parallel.blood) は同じ計算を行単位で分割する。CLI はファイル入力時に並列版を呼ぶ。Blood から使うときはエントリーポイントで `std.tasks.PoolTasks` を提供する。

```blood
provide { std.tasks.PoolTasks } {
    let opts = playground.pixelmatch.Options { threshold: 0.1 }
    let changed = playground.pixelmatch.count_parallel(a, b, opts)?
    std.sys.Stdio.write_out("$changed\n")?
}
```

入力が 65,536 画素未満、1 行だけ、またはプール幅が 1 の場合は単一スレッドで実行する。入力全体を読み取り専用で共有するため、担当範囲の上下でもアンチエイリアス判定に必要な画素を参照できる。出力先はタスクごとに重ならない。[`just ports-bench` の結果と計測方法](bench/PORTS.md) も参照。

## image の PNG 処理と pixelmatch を組み合わせる

```sh
just png decode before.png > before.rgba
just png encode 1920 1080 before.rgba > roundtrip.png
just png encode 1920 1080 before.rgba --standard > level6.png
just png count before.png after.png
just png diff before.png after.png > diff.png
just png diff before.png after.png --fast > fast.png
just png-test
just png-bench --threads 10
```

[`playground.png`](png.blood) は [mizchi/image 0.5.0](https://mooncakes.io/docs/mizchi/image@0.5.0) の PNG 処理を Blood に移植したもの。元実装のライセンスは [Apache-2.0](licenses/Apache-2.0.txt)。

- `decode(bytes)` は非インターレースの 8 ビット PNG を読み、幅、高さ、RGBA8 の `Vec<u8>` を持つ `Image` を返す。グレー、RGB、パレット、グレー＋アルファ、RGBA に対応する。パレットのインデックスは 8 ビットに限る。`tRNS`、連続する複数の IDAT、全チャンクの CRC と zlib のチェックサムを扱う。色管理や APNG のフレーム再生は行わない。
- `encode(image, kernel)` は RGBA8 の PNG を出力する。入力は左上から行順で 1 画素 4 バイト。最大幅は 1,048,576、最大画素数は 67,108,864。展開するバイト数もヘッダーから求めた行長と高さで制限する。
- `encode_with(image, kernel, mode)` は圧縮方式を指定できる。`encode` と CLI の既定は `.Balanced`（レベル 5）、`--fast` は `.Fast`（レベル 3）、`--standard` は `.Standard`（従来のレベル 6）。どれも可逆圧縮で、同一画像のフィルタ番号と残差も同じになる。`--fast` ではファイルが大きくなる場合がある。
- `filter_rows(image, kernel)` は各行の先頭にフィルタ番号を付けた圧縮前のデータを返す。`.Scalar`、`.Simd`、`.Parallel` の 3 通りで同じ結果になる。`encode` と `filter_rows` には `std.tasks.Tasks` を提供する。CLI は `PoolTasks` と `.Parallel` を使う。
- [CLI](png_cli.blood) の `count` と `diff` は両画像を展開してから、RGBA 配列を借用して既定の pixelmatch を実行する。画像全体をメモリに保持する。`count` は差分画像を確保しない。寸法が異なると終了コード 2 を返す。

[行フィルタ](png_filter.blood) は各行で None、Sub、Up、Average、Paeth の符号付き残差の絶対値を合計する。同点なら先の候補を選ぶ。[SIMD 版](png_simd.blood) は 16 バイトずつ 5 通りを採点し、選んだ 1 通りだけを書き込む。前行と同じで先頭画素の 4 バイトのうち 1 つでも非ゼロなら、Up が必ず選ばれるため採点を省く。並列化するのはエンコード時の行フィルタで、各タスクは元の画像の直前行を参照できる。

圧縮には Blood 標準の `std.compress.deflate` を使う。フィルタ後のデータが 64 KiB 以上なら、既定と速度優先の両モードで中央の 8 KiB をレベル 1 で試しに圧縮する。圧縮後に元の 31/32 以上のサイズが残れば、圧縮しにくい区間の探索を省けるレベル 6 に切り替える。中央のサンプルが画像全体を代表しない場合もある。

復元時は、RGBA の Paeth 行が 4 行連続するときに、各行で 1 画素ずつ位置をずらしてまとめて処理する。左と左上の成分が一致すると Paeth は真上の値を予測する。その状態で残差がゼロの区間では、直前の行から 48 バイト単位でコピーできる。展開用バッファは RGBA8 への変換を考慮して初回の確保を最大 16 MiB に制限し、必要に応じて拡張する。

`just png-test` は MoonBit の公開パッケージと libpng の両方で読み書きを照合する。Python 3.9 以降、`moon`、`cc`、`pkg-config`、libpng の開発ファイルが必要。[計測結果と出力サイズ](bench/PNG.md) も参照。

## parquet で整数列を読み書きする

```sh
sample=$(mktemp)
just parquet encode examples/columns.json > "$sample"
just parquet "$sample"             # 行数と列のメタデータ
just parquet "$sample" amount id   # 1 列ずつ JSON を出力
```

```jsonl
{"name":"amount","values":[-5,null,4294967296,0]}
{"name":"id","values":[1,2,3,4]}
```

- [読み込み](parquet.blood) では `open` がファイル全体のバイト列を借りてフッターを解析する。[`File.integers`](parquet_pages.blood) は選択した列の全行グループを順に復元し、`Vec<Option<i64>>` で返す。`physical` が 1 なら INT32、2 なら INT64。論理型の変換は行わない。列名は元実装に合わせて前後の空白と末尾の `:` を取り除く。
- [ページの復元](parquet_encoding.blood) は DataPage V1/V2、非圧縮、Snappy、Zstd、[PLAIN、辞書、RLE とビットパックの組み合わせ、DELTA_BINARY_PACKED](https://parquet.apache.org/docs/file-format/data-pages/encodings/) に対応する。1 ページあたり最大 16,777,216 値、展開後 256 MiB。Zstd の展開には Blood 標準の `std.compress.zstd` を使う。
- [書き込み](parquet_writer.blood) では `encode` に同じ行数の整数列を渡す。[JSON 例](examples/columns.json) の `bits` は 32 または 64 で、省略すると 64。NULL を含む列は optional になる。出力は 1 行グループ、各列 1 ページ、非圧縮 PLAIN。
- フラットなスキーマに限る。文字列や浮動小数点の列が混在しても整数列を取得できる。ネスト、繰り返し列、整数以外の値の復元、Gzip などほかの圧縮方式は未対応。

## 比較を再現する

`just test` で Blood 単体のテストが走る。`just ports-test` は移植分のテストをネイティブで実行した後、[比較スクリプト](tests/ports/check.py) が兄弟ディレクトリの MoonBit コードを一時ディレクトリにコピーし、JS ターゲットで実行する。Python 3、MoonBit の `moon`、Node.js が必要。

| 参照元と配置 | 照合する内容 |
| --- | --- |
| [mizchi/ripple](https://github.com/mizchi/ripple) 0.1.4 · `../ripple` | 7 回の更新ごとの結果と 3 クエリの実行回数 |
| [mizchi/pixelmatch](https://github.com/mizchi/pixelmatch-mbt) 0.6.2 · `../pixelmatch-mbt` | 6 種類の画像 × 3 設定で差分画素数と RGBA 全バイト |
| [mizchi/parquet](https://github.com/mizchi/parquet-mbt) 0.2.3 · `../parquet-mbt` | 同梱の Apache テストファイル 6 件で整数 95 列、NULL を含む 16,050 値 |

`python3 tests/ports/check.py parquet` のように 1 件だけ照合できる。`duckdb` コマンドがあれば、Blood の出力を DuckDB で読み、逆方向は DuckDB の `PARQUET_VERSION` を V1 と V2、圧縮を Snappy と Zstd に変えて作った 4 ファイルを各 6,000 行比較する。

移植元のライセンス表記は ripple が MIT、pixelmatch と parquet が [Apache-2.0](licenses/Apache-2.0.txt)。pixelmatch の元のアルゴリズムは [mapbox/pixelmatch](https://github.com/mapbox/pixelmatch) による。各ライブラリの対象機能を Blood で書き直した。
