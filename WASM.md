# Wasm ランタイム

WebAssembly のモジュールとコンポーネントを実行する AOT ランタイム。変換器は Blood で書いてあり、入力全体を 1 つの C プログラムに直して Clang でネイティブの実行ファイルにする。WASI は preview1 と 0.3、それに 0.3 のコンポーネントが実際に使う範囲の 0.2 に対応する。

```sh
just wasm-rt run app.wasm one two                 # 引数を渡して実行
just wasm-rt run --dir . --env LANG app.wasm      # カレントディレクトリと環境変数 LANG を見せる
just wasm-rt run --dir data::/ --env MODE=fast app.wasm
just wasm-rt compile app.wasm app                 # 単体で動く実行ファイルにする
just wasm-rt emit app.wasm > app.c                # 生成した C を見る

wasm-tools parse examples/shout.wat -o shout.wasm # コンポーネント 2 つの例
just wasm-rt run shout.wasm                       # HELLO, COMPONENT MODEL!
```

実行には Clang が要る（18 で確認）。モジュールかコンポーネントかは中身で見分ける。

`run` は、初めての入力では最適化を省いた実行ファイルを作ってすぐに動かし、最適化した版を裏で作る。次からは最適化した版を使い、起動だけで済む。初回が長くかかるプログラムも最後まで省いた版（約 3 倍遅い）で走るので、最初から速く動かしたいときは `BLOOD_WASM_TIER=best` を指定する。どちらも `~/.cache/blood-wasm` に置き、入力・Clang・設定が同じ間は使い回す。

[計測結果](bench/WASM.md) に、Wasmtime、Wasmer、WasmEdge、WAMR、WAVM との比較をまとめた。

## 対応範囲

| 種類 | 対応 | 未対応 |
| --- | --- | --- |
| コア | Wasm 2.0（SIMD、一括メモリ操作、参照型、複数値）、末尾呼び出し、複数メモリ、拡張定数式、relaxed SIMD、wide arithmetic | GC、例外、スレッド、memory64、型付き関数参照、ページサイズの変更 |
| Component Model | 値型の受け渡し、リソース、入れ子とエイリアス、複数の文字コード、post-return、`async`・`stream`・`future`（転送、キャンセル、バックプレッシャーを含む） | 協調スレッド（`thread.*`）、`error-context`、`map`、値の import/export と `start`、GC 型を使うもの |
| WASI 0.3 | `cli`、`clocks`、`random`、`filesystem` | `sockets`、`http`、`clocks/timezone` |
| WASI preview1 | 公式テストの全 72 本 | ソケットの作成（元の仕様にもない） |
| WASI 0.2 | `cli`、`clocks`、`random`、`filesystem`、`io` | `sockets`、`http`。今後も広げない |

Rust で WASI 0.3 のコンポーネントを作ると、標準ライブラリが 0.2 のインターフェースも読み込む。0.2 の層は、そのために残してある。

コンポーネントの型検査は、リンクと変換に必要な範囲だけを行う。仕様上は正しくないコンポーネントを受け入れることがあるので、信頼できない入力は `wasm-tools validate` に先に通す。コアモジュールの検証は仕様どおり行う。

動作を確かめたのは x86-64 の Linux だけ。macOS と AArch64 向けの分岐は書いてあるが、実行していない。

## しくみ

```text
.wasm ─ 解析と検証 ─┬─ コアモジュール ───────────────┬─ C ─┬─ clang -O0 ─ 初回の実行ファイル
                    └─ コンポーネントを組み立て ─ 接着関数 ┘     └─ clang -O3 ─ 次からの実行ファイル
```

**メモリ。** 線形メモリ 1 つに 8 GiB のアドレス空間を割り当て、有効な範囲だけを読み書きできるようにする。32 ビットの番地と 32 ビットのオフセットの和はここに収まるため、範囲外への参照は MMU が検出し、境界を調べる命令は要らない。先頭番地は定数にしてあるので、メモリの基準をレジスタに持たずに済む。

**コンパイル。** 1 つの C を、大きさがそろうように分けて全コアで同時にコンパイルする。短い関数は最適化するときだけ全員に見せ、分割をまたいで展開できるようにする。SIMD を使うモジュールは `-O0` では桁違いに遅いので、初回でも SIMD を使う関数だけは `-O1` にする。

**128 ビットの掛け算。** Wasm には積の上位 64 ビットを得る命令がなく、C や Rust のコンパイラは `__multi3` という関数を呼ぶ。[この関数を見つけて](wasm_wide.blood)、CPU の乗算命令 1 つを使う形に置き換える。名前や命令の並びには頼らず、書き込む値が 2^128 を法として積に等しいことを多項式の計算で確かめる。確かめられなければ、そのまま変換する。

**コンポーネント。** 組み立てには条件分岐がないため、どのインスタンスがどの関数を呼ぶかは変換時に決まる。[リンカー](wasm_component.blood) が定義列を順に評価して配置を済ませ、境界をまたぐ呼び出しごとに [専用の C の関数](wasm_adapter.blood) を作る。送る側のメモリから受ける側のメモリへ直接写し、間にホストの表現を挟まない。数値だけの呼び出しは Clang が展開し、呼び出し自体が消えることもある。

**非同期。** 関数の途中で待つには、`waitable-set.wait` や同期で待つ `stream.read` のような組み込み関数が要る。これを 1 つも取り込んでいないコンポーネントの関数は必ず戻ってくるので、`async` でも呼び出し側のスタックの上でそのまま走らせる。途中で待てる関数は [専用のスタック](wasm_async.blood) で始める。どちらも、相手が待たずに終われば結果はその場で返り、待ち合わせの手続きは要らない。コールバック形式の関数は、待つ間スタックを返す。ストリームは両端がそろった時点で、書く側のメモリから読む側のメモリへ 1 回だけ写す。

**WASI 0.3 のストリーム。** ファイルと標準入出力は、ゲストが用意した領域に OS から直接読み書きする。標準入力のストリームをそのまま標準出力に渡すような、ホスト同士をつなぐ場合だけ 64 KiB の緩衝を使う。待つのは読み取りとタイマーで、書き込みとファイル操作は終わるまで他のタスクも止まる。

| ファイル | 役割 |
| --- | --- |
| [`wasm_reader`](wasm_reader.blood)、[`wasm_module`](wasm_module.blood)、[`wasm_layout`](wasm_layout.blood) | バイナリの解析と、プログラム全体での番号付け |
| [`wasm_code`](wasm_code.blood)、[`wasm_simd`](wasm_simd.blood)、[`wasm_wide`](wasm_wide.blood) | 関数本体の検証と C への変換、128 ビットの積の検出 |
| [`wasm_program`](wasm_program.blood)、[`wasm_runtime`](wasm_runtime.blood) | C 全体の組み立てと実行時の部品 |
| [`wasm_component`](wasm_component.blood)、[`wasm_adapter`](wasm_adapter.blood)、[`wasm_async`](wasm_async.blood) | コンポーネントのリンク、受け渡し、非同期 |
| [`wasm_wasi`](wasm_wasi.blood)、[`wasm_host`](wasm_host.blood)、[`wasm_wasi2`](wasm_wasi2.blood)、[`wasm_wasi3`](wasm_wasi3.blood) | WASI のホスト |
| [`wasm_engine`](wasm_engine.blood)、[`wasm_cli`](wasm_cli.blood) | Clang の起動とコマンド |

## 設定

| 環境変数 | 既定 | 意味 |
| --- | --- | --- |
| `BLOOD_CC` | `clang` | 使う Clang |
| `BLOOD_WASM_CPU` | `native` | `-march` の値。別の機械で動かす実行ファイルには `x86-64-v3` などを指定する |
| `BLOOD_WASM_TIER` | なし | `best` なら、初回も最適化が終わるまで待ってから動かす |
| `BLOOD_WASM_OPT` | `3` | 最適化レベル。`1` ならコンパイルが速い |
| `BLOOD_WASM_STRICT` | なし | 値があれば、結果を使わない読み込みも必ず行う |
| `BLOOD_WASM_CHUNK` | `80000` | 並列にコンパイルする単位（生成した C のバイト数）。`0` なら分けない |
| `BLOOD_WASM_CFLAGS` | なし | Clang へ追加で渡す指定 |
| `BLOOD_WASM_CACHE` | `~/.cache/blood-wasm` | `run` の結果の置き場所 |

既定の設定では、結果を使わない読み込みを Clang が消すことがある。消えた読み込みが範囲外だった場合、仕様なら停止するところを通り過ぎる。停止の有無まで仕様に合わせるには `BLOOD_WASM_STRICT=1` を使う。範囲外のメモリに触れないことは、どちらの設定でも変わらない。

`compile` の出力は、起動時に `WASM_DIRS`（改行区切りの `ホスト側::ゲスト側`）と `WASM_ENV`（ゲストに見せる環境変数の名前をカンマで区切ったもの）を読む。

## テスト

```sh
just wasm-rt-test
```

`../webassembly` に [testsuite](https://github.com/WebAssembly/testsuite)、[component-model](https://github.com/WebAssembly/component-model)、[wasi-testsuite](https://github.com/WebAssembly/wasi-testsuite)（`prod/testsuite-base` ブランチ）を clone し、Clang、`wasm-tools`、Rust の `wasm32-wasip2` ターゲットを入れておく。

コアとコンポーネントの仕様テストは 59,070 件が成功、失敗は 0 件。残る 5,905 件は、未対応の機能を使うなどの理由で実行しない。

