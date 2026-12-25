# SQLite の Blood 版

SQL の解析から B-tree、ジャーナルまでを Blood 0.0.22 だけで書いた SQLite。[SQLite 3.55.0](https://www.sqlite.org/) を基準にし、同じ SQL に同じ値・型・列名・エラーを返すこと、同じファイルを交互に読み書きできることを確かめている。実行時に SQLite 本体は不要。テストで正解を得るためにだけ使う。

テストの入力と、互換を直す手順は [mizchi/sqlike](https://github.com/mizchi/sqlike) にならった。Blood には純 Blood 製の SQLite エンジン [bsqlite](https://github.com/anomalyco/blood/tree/dev/pkg/bsqlite) が別にある。こちらはそれを使わず、本家のソースを読みながら一から書いた実験で、用途があるなら bsqlite を先に検討するほうがよい。

## 使う

```sh
just sqlite :memory: "SELECT 7 / 2, 7 / 2.0, '3' + 4"      # 3|3.5|7
just sqlite demo.db "CREATE TABLE t(id INTEGER PRIMARY KEY, name); INSERT INTO t(name) VALUES('りんご'), ('みかん')"
just sqlite --header demo.db "SELECT * FROM t WHERE name LIKE 'り%'"
just sqlite demo.db < script.sql
just sqlite demo.db "EXPLAIN QUERY PLAN SELECT * FROM t WHERE id = 1"
```

結果は `|` 区切りで、NULL は空欄。失敗した文で止まり、終了コード 1 を返す。それより前の文の結果は残る。`demo.db` は `sqlite3` コマンドでもそのまま開ける。

Blood からは `Db` を使う。値は `?` に渡し、SQL へ文字列として埋め込まない。

```blood
let db = playground.sqlite.Db.open("demo.db")?
let a = db.execute("SELECT id, name FROM t WHERE id > ?1", [.Int(0)])?
for row in a.rows {
    // row は [Value]。Value は Null / Int / Real / Text / Blob
}
```

`random()` の種と現在時刻は `db.random` と `db.now`（Unix 時刻のミリ秒）に入れる。CLI は起動時に両方を設定する。

## 本家との照合結果

Python 3.13 の `sqlite3`（SQLite 3.55.0、ソース ID `2026-12-07 14:18:39 c63252be05c6…`）と比べた。行の順序、値の型（実数はビット列）、列名、エラーの分類、`changes()`・`total_changes()`・`last_insert_rowid()` がすべて一致したときだけ「一致」と数える。両方がエラーでも、分類が違えば不一致とする。

| テスト | 内容 | 一致 |
|---|---|---:|
| `differential` | sqlike の差分テスト。1 件が複数の文からなり、計 12,503 文 | 610 / 610 |
| `expression` | sqlike の式テスト | 7,776 / 7,776 |
| `scalar` | sqlike の関数テスト | 4,009 / 4,009 |
| `float` | sqlike の実数の表示と丸め | 528 / 528 |
| `select1` | sqllogictest の select1（本家の記録とも照合） | 1,031 / 1,031 |
| `local` | このリポジトリで見つけた違いの再現例。計 2,533 文 | 102 / 102 |
| sqllogictest 全体 | 公式の全 622 ファイル。本家の記録と照合 | 5,939,879 / 5,939,879 |
| `features`（監査） | sqlike の機能一覧。未対応も分母に含む | 732 / 747 |

- `differential` から `local` までの 6 つは `just sqlite-test` で走り、1 件でも違えば失敗する。除外リストはない。
- sqllogictest は `just sqlite-logic`（約 30 秒。初回に約 116 MB を取得する）。ほかの DB 専用と印の付いた 1,480,844 件は、本家で流すときと同じく対象外。本家のソースに付く Tcl のテストは、内部の C API を使うものが多く、流していない。
- 速い実行方式（[一括実行](#速度)）は小さい表では使わないので、上のすべてを `--batch 0`（必ず試みる）と `--batch 0:3`（3 行ずつ処理する）でも流し、同じ結果になることを確かめている。
- [ファイルの照合](tests/sqlite/files.py)は、1 つのファイルを本家と交互に書き換え、内容と本家の `integrity_check` を比べる。一括実行の有無を変えて 12 通りずつ、3,149 件の変更で一致した。まとめて書いた木も、ページの大きさを 4 通りに変えて本家に検査させている。ロックの競合、書きかけのジャーナルからの復旧、壊れたファイルを断ることも確かめる。二つのファイルへのコミットは、途中で強制終了してもう一方の実装に復旧させ、片方だけ新しくならないことを 40 回ずつ見る。
- [乱数で作った SQL の照合](tests/sqlite/fuzz.py)は、`just sqlite-test` の 200 通りでは値の違いが出ない。範囲を広げた 4,000 通り、約 23 万文では、行の順序だけの違いが 242 件、値の違いが 1 件残った。順序だけの違いと数えるのは、SQL が順序を決めていないとき（`ORDER BY` がない、同順位の行、`group_concat` の連結順）に限る。値の違いは、`1` と `1.0` のように等しい値のうちどちらを `UNION` が残すかで、原因は行の順序にある。`GROUP BY` や `DISTINCT` でも、種によって同じ違いが出る。違いが見つかった種はそこで打ち切るので、同じ種の後続の文は数に入っていない。この件数は、一括実行を使わない設定でも、必ず使う設定でも変わらない。
- [一括実行を狙った照合](tests/sqlite/bulk.py)は、型のそろった表を作り、3 行ずつの処理で約 5.9 万文、4,000 行までの表で約 1.9 万文を比べた。残ったのは行の順序だけの違いが 21 件。

監査で一致しなかった 15 件の内訳。

| 区分 | 件数 | 項目 |
|---|---:|---|
| 未対応（エラーを返す） | 8 | `CREATE VIRTUAL TABLE`、FTS5、FTS3、R-Tree、dbstat、バイトコードを出す `EXPLAIN`、`PRAGMA compile_options`、`PRAGMA function_list` |
| ビルドごとに違う値 | 4 | `sqlite_source_id()`、`sqlite_compileoption_get()`、`sqlite_compileoption_used()`、`PRAGMA module_list` |
| 実数の最下位ビット | 2 | `atanh(0.5)`、`cos(1)` |
| テストの都合 | 1 | 値を渡さない `:x`。Python 側が実行前に拒否する |

## 互換を直す手順

1. **違いを見つける。** `just sqlite-audit` か、`python3 tests/sqlite/fuzz.py --seeds 1200 --start 10000` のように種の範囲を変えて流す。違いがあれば、再現に必要な文だけに縮めて表示する。
2. **先に失敗させる。** 最小の例を [`local.jsonl`](tests/sqlite/corpus/local.jsonl) に 1 行で足し、`python3 tests/sqlite/check.py local -k 名前` が落ちることを見る。期待値は書かない。正解は毎回、本家に同じ文を流して得る。
3. **本家のソースを読んで直す。** 例に合わせた特別扱いはしない。直せない SQL は、黙って読み飛ばさずエラーにする。
4. **全体を流す。** `just check` と `just sqlite-test`、実行の仕組みを変えたときは `just sqlite-logic` と `just sqlite-logic --batch 0` も。既存の例は消さず、差を許すリストも作らない。

`check.py` は `differential` などの名前で種類を、`-k` で識別子や SQL の一部を絞る。`EXPLAIN QUERY PLAN` は説明文だけを比べる。Python に付いてくる SQLite が 3.55.0 でないときは注意が出る。行の順序や丸めは版によって変わるので、その状態で出た差はまず版の違いを疑う。

sqlike のテストを取り込み直すには、Node.js 24 以降で `node tests/sqlite/import-sqlike.mjs ../sqlike` を実行する。[取り込み元のコミット](tests/sqlite/corpus/source.json)も更新される。

## 対応していないもの、違うもの

**SQL**

- 仮想テーブルのモジュール（FTS3/4/5、R-Tree、geopoly、dbstat）、拡張の読み込み、バイトコードを出す `EXPLAIN`。いずれもエラーになる。
- 括弧の入れ子は 1,000 段まで。本家は括弧だけなら段数に数えない。
- `ORDER BY` のない問い合わせの行順。[計画](sqlite/plan.blood)は本家の費用計算を移植したもので多くは一致するが、ふつうの表を読む副問い合わせの平坦化、コルーチン、ふつうの表で複数の索引を使う `OR`、スキップスキャン、式の索引だけで答える最適化がない。行順に依存する `group_concat` や `LIMIT` の結果も変わりうる。表を読む順番が違うため、本家が読まずに済ませる行のエラー（`bad JSON path` など）を報告することもある。
- `json_each` や `pragma_*` などの表値関数を副問い合わせ・ビュー・CTE の中で使い、外側から `json` や `arg` の列に条件を付けたときは、本家と同じく条件を引数として内側へ渡す（[flatten.blood](sqlite/flatten.blood)）。ただし `UNION ALL` を腕ごとに分けた結果、FROM の項が 60 を超えるときはエラーにする。
- 表値関数の引数を決められず本家が `no query solution` で断る文の一部は、実行できて行を返す。
- 結合の中で `pragma_*` の引数に存在しないスキーマ名が渡るとき、本家が 0 行を返しても `unknown database` になる場合がある。
- 本家が最適化で捨てる場所（`EXISTS` の結果の列など）にある誤った集約関数は、本家では黙って通るが、エラーにする。1 つの文に誤りがいくつもあるとき、エラーに出る関数名が違うことがある。
- `EXPLAIN QUERY PLAN` の `id` は連番。FROM の副問い合わせやウィンドウ関数の説明文は、この実装の動きに合わせている。
- 並べ替えが必要な `LIMIT` つきの問い合わせは全行を計算する。返さない行で起きる整数のあふれなどを、本家より先に報告することがある。
- 性能だけに関わる `PRAGMA` は値を覚えて返すだけで、動作は変わらない。
- 途中で失敗した `SELECT` は、エラーだけを返す。本家は失敗するまでの行を先に返す。この行が合っていることは sqllogictest の照合でだけ確かめていて、`check.py` では比べていない。
- 三角関数と双曲線関数は、最下位の 1〜2 ビットが違うことがある。

**ファイル**

- 開くときに全ページをメモリーに読み、コミットのときに変わったページだけをロールバックジャーナル経由で書く。大きなファイルには向かない。
- トランザクションの中で見える内容は、本家と同じく、ファイルごとに最初に読み書きした時点で決まる。トリガー、`pragma_*` 関数、`ATTACH` の式の中の問い合わせだけが読むファイルも同じ。
- 文と文の間はロックを持たない。書き込む直前に、ほかの接続が変更していないかを確かめ、変わっていれば `database is locked` を返す。`BEGIN IMMEDIATE` もロックを取らない。`busy_timeout` で待つこともない。
- WAL モードと `auto_vacuum` のファイルは読み取り専用。WAL モードでは変更の有無をヘッダーから見分けられないので、文ごとに（トランザクションの中では最初に使うときに）ファイル全体を読み直す。そのとき書き戻していないログがあればエラーにする。UTF-16 のファイルは開かない。
- `ATTACH` した複数のファイルへのコミットは、本家と同じ親ジャーナルを使い、途中で失敗しても電源が落ちても、すべて新しいかすべて元のままになる。復旧は本家と互いにできる。ただし、最初のファイルのパスが 500 バイトを超えるとコミットできない。

## 速度

`just sqlite-bench`。Intel Xeon 2.10 GHz（4 コアの仮想マシン）、10 万行、メモリー上、21 回の中央値。結果が本家と一致することも確かめている。比較の相手は Python 3.13 に付く SQLite 3.55.0。

| 処理 | 本家 (ms) | Blood (ms) | 本家の何倍速いか |
|---|---:|---:|---:|
| 行の挿入 | 38.09 | 2.80 | 13.6 |
| 小さい表の挿入 | 18.78 | 0.85 | 22.2 |
| 索引の作成 | 23.64 | 1.46 | 16.2 |
| 全件の集計 | 7.78 | 0.43 | 18.3 |
| GROUP BY | 42.48 | 1.73 | 24.6 |
| 主キーの参照 | 3.25 | 0.29 | 11.2 |
| 索引で結合 | 17.28 | 0.49 | 35.0 |
| 並べ替え | 17.98 | 1.05 | 17.1 |
| 更新 | 6.24 | 0.30 | 20.8 |
| 削除 | 6.62 | 0.14 | 45.9 |

- 時間はどちらもプロセスの中で測り、構文解析から結果の行を得るまでを含む。Blood 版は別のプロセスなので、Python との JSON のやり取り（1 文に約 0.3 ms）は含めていない。含めた時間も `just sqlite-bench` に出る。
- 倍率は測るたびに動く。4 回測った中で最も低かったのは「主キーの参照」の 10.9 倍。100 万行では 13〜138 倍、1 万行では 6〜15 倍、1,000 行では 1.1〜5.0 倍だった。
- **メモリー上の挿入・索引の作成・更新・削除は、ページをまだ書いていない時間。** 変更は列の写しにだけ入れておき、ページが要る文（`BEGIN`、`PRAGMA`、行ごとの実行など）が来たときに書く。10 万行の表と索引 1 つを書き戻すのに約 13 ms かかる。挿入と索引の作成に書き戻しまで含めると、本家の約 3.6 倍になる。

### 速くならない使い方

10 倍になるのは、数万行以上を型のそろった列でまとめて扱う文だけ。1 行ずつの文や、一括実行が扱わない機能は本家より遅い。`just sqlite-bench --mix` の結果（9 回の中央値）。

| 処理 | 本家 (ms) | Blood (ms) | 本家の何倍速いか |
|---|---:|---:|---:|
| 10 万行をそのまま返す | 78.06 | 11.05 | 7.1 |
| 1 割の UPDATE と 1 行の INSERT を交互に 5 回 | 32.18 | 7.05 | 4.6 |
| 主キーで 1 行 SELECT、1000 回 | 11.50 | 12.16 | 0.95 |
| LIKE の部分一致 5 回 | 30.41 | 32.19 | 0.94 |
| 1 行ずつ INSERT、1000 回 | 14.52 | 18.94 | 0.77 |
| 1 行の INSERT と全件の集計を交互に 10 回 | 57.66 | 92.02 | 0.63 |
| 索引で 100 行の合計、200 回 | 17.50 | 27.97 | 0.63 |
| 主キーで 1 行 UPDATE、1000 回 | 12.06 | 20.48 | 0.59 |
| BEGIN の中で INSERT、1000 回 | 10.27 | 19.73 | 0.52 |
| 相関のある副問い合わせ | 57.57 | 159.95 | 0.36 |
| ウィンドウ関数 | 77.87 | 301.42 | 0.26 |
| UNION で重複を除く | 11.31 | 47.86 | 0.24 |
| 全件を調べて 1 行 UPDATE、10 回 | 46.70 | 224.27 | 0.21 |
| 型の混じる列の集計 10 回 | 55.31 | 290.76 | 0.19 |

ディスク上のファイルでは、読むだけの文はメモリー上と同じくらい速い（11〜34 倍）。書き込みはその文のうちにページとジャーナルを書くので差が縮み、挿入は 3.0 倍、索引の作成は 2.5 倍、1 割の行の更新は 0.85 倍、削除は 0.63 倍だった（`just sqlite-bench --file`）。

### 一括実行

行ごとの実行は、構文木を 1 行につき 1 回たどる。一括実行は、[同じ計画](sqlite/plan.blood)を使い、列ごとに並べた値を 2,048 行ずつ処理する。

1. 512 行以上の表を走査する文で、使う列だけをページから写しに読み込む。
2. 式を[列単位の命令の並び](sqlite/lane.blood)に直し、条件、結合、集約、並べ替えを写しの上で計算する。
3. 扱えない式、型の混じる列、整数のあふれなどに出会ったら、途中の結果を捨てて行ごとの実行でやり直す。エラーの内容と順序は、行ごとの実行が決める。
4. 表の 1/32 以上が変わる書き込みは、写しを書き換えてから [B-tree を下から組み立て直す](sqlite/pile.blood)。トランザクションの中とファイルでは、その文のうちにページへ書く。

写しの分だけ、メモリーを余分に使う。使わないようにするには `d.batch = std.u64.MAX`（CLI の `--lines` では `--batch off`）。

## コードを読む順番

| 段階 | ファイル |
|---|---|
| 字句と構文 | [lex](sqlite/lex.blood)、[parse](sqlite/parse.blood)、[statement](sqlite/statement.blood)、[ast](sqlite/ast.blood) |
| 名前と型の解決 | [resolve](sqlite/resolve.blood)、[select](sqlite/select.blood)、[catalog](sqlite/catalog.blood) |
| 計画 | [plan](sqlite/plan.blood)、[explain](sqlite/explain.blood) |
| 問い合わせの実行 | [query](sqlite/query.blood)、[eval](sqlite/eval.blood)、[aggregate](sqlite/aggregate.blood)、[window](sqlite/window.blood) |
| 一括実行 | [strip](sqlite/strip.blood)（列の写し）、[lane](sqlite/lane.blood)（列単位の計算）、[batch](sqlite/batch.blood)（式の変換）、[drive](sqlite/drive.blood)（走査と結合）、[haul](sqlite/haul.blood)（集約と並べ替え）、[bulk](sqlite/bulk.blood)（書き込み）、[pile](sqlite/pile.blood)（木の組み立て） |
| 変更の実行 | [program](sqlite/program.blood)、[write](sqlite/write.blood)、[ddl](sqlite/ddl.blood)、[alter](sqlite/alter.blood) |
| 値と関数 | [value](sqlite/value.blood)、[real](sqlite/real.blood)、[func](sqlite/func.blood)、[printf](sqlite/printf.blood)、[date](sqlite/date.blood)、[json](sqlite/json.blood) |
| 保存 | [btree](sqlite/btree.blood)、[pager](sqlite/pager.blood)、[session](sqlite/session.blood)、[disk](sqlite/disk.blood) |

[connect.blood](sqlite/connect.blood) の `Db.execute` が入口になる。[disk_tests.blood](sqlite/disk_tests.blood) は、コミット（1 行ずつの書き込み、まとめた書き込み、複数のファイル）と `VACUUM` のあらゆる地点で電源を落とし、変更が全部残るか全部消えることを Blood のシミュレーターで確かめる。

## 出典とライセンス

- テストの入力は [mizchi/sqlike](https://github.com/mizchi/sqlike) から変換した。[MIT ライセンス](licenses/sqlike-MIT.txt)。
- `select1.test` は [sqllogictest](https://www.sqlite.org/sqllogictest/) のもので、CC0 を選んで使う。[取得元とハッシュ値](tests/sqlite/corpus/source.json)。
- 計画、丸め、書式化、日時、JSON などの算法は、パブリックドメインの [SQLite](https://www.sqlite.org/copyright.html) のソースに合わせた。
