# Wasm ランタイム

WebAssembly のモジュールとコンポーネントを実行する AOT ランタイム。変換器は Blood で書いてある。初回は C を経ずに機械語へ直してすぐ動かし、次からは C に直して Clang で最適化した実行ファイルを使う。WASI は preview1 と 0.3、それに 0.3 のコンポーネントが実際に使う範囲の 0.2 に対応する。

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

`run` は、初めての入力では機械語へ直接変換してすぐに動かし、最適化した版を裏で作る。次からは最適化した版を使い、起動だけで済む。初回が長くかかるプログラムも最後まで初回用の版で走るので、最初から最速で動かしたいときは `BLOOD_WASM_TIER=best` を指定する。どちらも `~/.cache/blood-wasm` に置き、入力・Clang・設定が同じ間は使い回す。

機械語への直接変換は、次の環境で使う。それ以外では初回も Clang（`-O0`）で作り、計測に使った機械では 0.2〜1.1 秒かかった。

| CPU | OS | 確かめ方 |
| --- | --- | --- |
| x86-64（AVX2 と BMI2 を持つ `x86-64-v3` 以上） | Linux | 実機で全テスト |
| AArch64（内積命令を持つもの。Apple Silicon は全機種） | Linux | QEMU のエミュレーションで全テスト |
| AArch64 | macOS | **未実行。** 生成した C が macOS のヘッダでコンパイルできることだけを確かめた |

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

## しくみ

```text
.wasm ─ 解析と検証 ─ コンポーネントなら組み立て ─┬─ 機械語 ─ 台と組み合わせる ─ 初回の実行
                                                  └─ C ─ clang -O3 ─────────── 次からの実行ファイル
```

**メモリ。** 線形メモリ 1 つに 8 GiB のアドレス空間を割り当て、有効な範囲だけを読み書きできるようにする。32 ビットの番地と 32 ビットのオフセットの和はここに収まるため、範囲外への参照は MMU が検出し、境界を調べる命令は要らない。先頭番地は定数にしてあるので、メモリの基準をレジスタに持たずに済む。例外は AArch64 の初回用の機械語で、64 ビットの定数を 1 命令に書けないため、先頭番地をレジスタ 1 つに入れたままにする。

**初回の変換。** [関数本体を先頭から 1 回読みながら](wasm_fast.blood)、そのまま機械語を書く。スタックの値はレジスタ、定数、ローカル変数のどれかとして覚えておき、使うときに初めて命令にする。よく使うローカル変数は、先に関数を 1 度検証したときに数えておき、レジスタに置き続ける。比較の直後の分岐や、番地への定数の加算は 1 つの命令にまとめる。レジスタの割り当てまでは x86-64 と AArch64 で共通で、[命令を選ぶところから先](wasm_target.blood) だけを CPU ごとに書いた。

**台。** WASI などの実行環境は入力によらないので、[空の区画を固定番地に置いた実行ファイル](wasm_first.blood) として一度だけ Clang で作る。2 本目からは、台の写しに機械語を足して ELF のヘッダを書き換えるだけで済み、Clang もリンカーも動かさない。コンポーネントの台には WASI に加えて、ハンドルの表や待ち合わせを扱う関数も入れておく。

AArch64 では台を写さず、機械語を別のファイルに置いて、台が起動時に読み込む。macOS では、署名した実行ファイルを書き換えると起動できなくなり、低い番地も使えないため。コードの番地は実行するまで決まらないので、コードの中は相対の分岐だけでつなぎ、関数を指す値には読み込むときに先頭の番地を足す。

**最適化するコンパイル。** 1 つの C を、大きさがそろうように分けて全コアで同時にコンパイルする。短い関数は全員に見せ、分割をまたいで展開できるようにする。

**128 ビットの掛け算。** Wasm には積の上位 64 ビットを得る命令がなく、C や Rust のコンパイラは `__multi3` という関数を呼ぶ。[この関数を見つけて](wasm_wide.blood)、CPU の乗算命令 1 つを使う形に置き換える。名前や命令の並びには頼らず、書き込む値が 2^128 を法として積に等しいことを多項式の計算で確かめる。確かめられなければ、そのまま変換する。初回の変換では行わない。

**コンポーネント。** 組み立てには条件分岐がないため、どのインスタンスがどの関数を呼ぶかは変換時に決まる。[リンカー](wasm_component.blood) が定義列を順に評価して配置を済ませ、境界をまたぐ呼び出しごとに [専用の関数](wasm_adapter.blood) を作る。送る側のメモリから受ける側のメモリへ直接写し、間にホストの表現を挟まない。この関数は Wasm の命令で書き、[1 つのモジュールにまとめて](wasm_glue.blood) プログラムに加えるので、初回用の機械語にも、最適化する C にも、ゲストのコードと同じ変換器で直せる。数値だけの呼び出しは、最適化した版では Clang が展開し、呼び出し自体が消えることもある。

**非同期。** 関数の途中で待つには、`waitable-set.wait` や同期で待つ `stream.read` のような組み込み関数が要る。これを 1 つも取り込んでいないコンポーネントの関数は必ず戻ってくるので、`async` でも呼び出し側のスタックの上でそのまま走らせる。途中で待てる関数は [専用のスタック](wasm_async.blood) で始める。どちらも、相手が待たずに終われば結果はその場で返り、待ち合わせの手続きは要らない。コールバック形式の関数は、待つ間スタックを返す。ストリームは両端がそろった時点で、書く側のメモリから読む側のメモリへ 1 回だけ写す。

**WASI 0.3 のストリーム。** ファイルと標準入出力は、ゲストが用意した領域に OS から直接読み書きする。標準入力のストリームをそのまま標準出力に渡すような、ホスト同士をつなぐ場合だけ 64 KiB の緩衝を使う。待つのは読み取りとタイマーで、書き込みとファイル操作は終わるまで他のタスクも止まる。

| ファイル | 役割 |
| --- | --- |
| [`wasm_reader`](wasm_reader.blood)、[`wasm_module`](wasm_module.blood)、[`wasm_layout`](wasm_layout.blood) | バイナリの解析と、プログラム全体での番号付け |
| [`wasm_code`](wasm_code.blood)、[`wasm_simd`](wasm_simd.blood)、[`wasm_wide`](wasm_wide.blood) | 関数本体の検証と C への変換、128 ビットの積の検出 |
| [`wasm_program`](wasm_program.blood)、[`wasm_runtime`](wasm_runtime.blood) | C 全体の組み立てと実行時の部品 |
| [`wasm_check`](wasm_check.blood)、[`wasm_fast`](wasm_fast.blood)、[`wasm_target`](wasm_target.blood) | 初回の変換。関数本体の検証と集計、レジスタの割り当て、CPU の切り替え |
| [`wasm_x64`](wasm_x64.blood)、[`wasm_x64_ops`](wasm_x64_ops.blood)、[`wasm_x64_simd`](wasm_x64_simd.blood) | x86-64 の命令の選択と符号化 |
| [`wasm_a64`](wasm_a64.blood)、[`wasm_a64_ops`](wasm_a64_ops.blood)、[`wasm_a64_simd`](wasm_a64_simd.blood) | AArch64 の命令の選択と符号化 |
| [`wasm_blob`](wasm_blob.blood)、[`wasm_first`](wasm_first.blood)、[`wasm_elf`](wasm_elf.blood) | 番地の割り当て、台、実行ファイルの組み立て |
| [`wasm_component`](wasm_component.blood)、[`wasm_adapter`](wasm_adapter.blood)、[`wasm_glue`](wasm_glue.blood)、[`wasm_async`](wasm_async.blood) | コンポーネントのリンク、受け渡し、非同期 |
| [`wasm_wasi`](wasm_wasi.blood)、[`wasm_host`](wasm_host.blood)、[`wasm_wasi2`](wasm_wasi2.blood)、[`wasm_wasi3`](wasm_wasi3.blood) | WASI のホスト |
| [`wasm_engine`](wasm_engine.blood)、[`wasm_cli`](wasm_cli.blood) | Clang の起動とコマンド |

## 設定

| 環境変数 | 既定 | 意味 |
| --- | --- | --- |
| `BLOOD_CC` | `clang` | 使う Clang |
| `BLOOD_WASM_CPU` | `native` | `-march`（AArch64 では `-mcpu`）の値。別の機械で動かす実行ファイルには `x86-64-v3` などを指定する |
| `BLOOD_WASM_TIER` | なし | `best` なら、初回も最適化が終わるまで待ってから動かす。`quick` なら最適化した版を作らず、`compile` も初回用の版を出力する |
| `BLOOD_WASM_OPT` | `3` | 最適化レベル。`1` ならコンパイルが速い |
| `BLOOD_WASM_STRICT` | なし | 値があれば、結果を使わない読み込みも必ず行う |
| `BLOOD_WASM_CHUNK` | `80000` | 並列にコンパイルする単位（生成した C のバイト数）。`0` なら分けない |
| `BLOOD_WASM_CFLAGS` | なし | 最適化する Clang へ追加で渡す指定。初回用の台には使わない |
| `BLOOD_WASM_CACHE` | `~/.cache/blood-wasm` | `run` の結果の置き場所 |

初回用の版は、結果を使わない読み込みも省かない。最適化した版では、結果を使わない読み込みを Clang が消すことがある。消えた読み込みが範囲外だった場合、仕様なら停止するところを通り過ぎる。停止の有無まで仕様に合わせるには `BLOOD_WASM_STRICT=1` を使う。範囲外のメモリに触れないことは、どちらの設定でも変わらない。

`compile` の出力は、起動時に `WASM_DIRS`（改行区切りの `ホスト側::ゲスト側`）と `WASM_ENV`（ゲストに見せる環境変数の名前をカンマで区切ったもの）を読む。

## テスト

```sh
just wasm-rt-test        # この機械の CPU で
just wasm-rt-test-arm    # x86-64 の Linux で、AArch64 の機械語を QEMU で
```

`../webassembly` に [testsuite](https://github.com/WebAssembly/testsuite)、[component-model](https://github.com/WebAssembly/component-model)、[wasi-testsuite](https://github.com/WebAssembly/wasi-testsuite)（`prod/testsuite-base` ブランチ）を clone し、Clang、`wasm-tools`、Rust の `wasm32-wasip2` ターゲットを入れておく。`wasm-rt-test-arm` には `qemu-aarch64-static` と AArch64 用の libc（Ubuntu なら `qemu-user-static` と `libc6-dev-arm64-cross`）も要る。

macOS では、Wasm ランタイムに関わるファイルを変えた PR ごとに、[GitHub Actions の Apple Silicon の Mac](.github/workflows/wasm-macos.yml) で `wasm-rt-test` と同じ内容を実行する。

コアとコンポーネントの仕様テストは、x86-64 と AArch64、初回の変換と C を経る変換の 4 通りのどれでも 59,070 件が成功、失敗は 0 件。残る 5,905 件は、未対応の機能を使うなどの理由で実行しない。

このほかに、`wasm-tools smith` で作ったランダムなモジュールを両方の変換で動かし、戻り値と停止の理由を比べた。x86-64 で約 12 万回、AArch64 で約 6 万回呼び出し、食い違いはなかった。この比較で、C を経る変換が文法に合わない C を出す不具合が 2 件見つかり、直した。

