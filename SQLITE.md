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
| `local` | このリポジトリで見つけた違いの再現例。計 1,122 文 | 34 / 34 |
| `features`（監査） | sqlike の機能一覧。未対応も分母に含む | 732 / 747 |

- 上の 6 つは `just sqlite-test` で走り、1 件でも違えば失敗する。除外リストはない。
- [ファイルの照合](tests/sqlite/files.py)は、1 つのファイルを本家と交互に書き換え、内容と本家の `integrity_check` を比べる。24 通り、6,298 件の変更で一致した。ロックの競合と、書きかけのジャーナルからの復旧も両方向で確かめる。
- [乱数で作った SQL の照合](tests/sqlite/fuzz.py)は、`just sqlite-test` の 200 通りでは値の違いが出ない。範囲を広げた 4,500 通り、約 26 万文では、行の順序だけの違いが 253 件、値の違いが 2 件残った。2 件とも、`0` と `0.0` のように等しい値のうち先に見つかったほうを `DISTINCT` や `UNION` が残すためで、原因は行の順序にある。ほかに、本家が乱数で rowid を選んだため比べられないものが 2 件あった。違いが見つかった種はそこで打ち切るので、同じ種の後続の文は数に入っていない。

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
4. **全体を流す。** `just check` と `just sqlite-test`。既存の例は消さず、差を許すリストも作らない。

`check.py` は `differential` などの名前で種類を、`-k` で識別子や SQL の一部を絞る。`EXPLAIN QUERY PLAN` は説明文だけを比べる。Python に付いてくる SQLite が 3.55.0 でないときは注意が出る。行の順序や丸めは版によって変わるので、その状態で出た差はまず版の違いを疑う。

sqlike のテストを取り込み直すには、Node.js 24 以降で `node tests/sqlite/import-sqlike.mjs ../sqlike` を実行する。[取り込み元のコミット](tests/sqlite/corpus/source.json)も更新される。

## 対応していないもの、違うもの

**SQL**

- 仮想テーブルのモジュール（FTS3/4/5、R-Tree、geopoly、dbstat）、拡張の読み込み、バイトコードを出す `EXPLAIN`。いずれもエラーになる。
- 括弧の入れ子は 1,000 段まで。本家は括弧だけなら段数に数えない。
- `ORDER BY` のない問い合わせの行順。[計画](sqlite/plan.blood)は本家の費用計算を移植したもので多くは一致するが、副問い合わせの平坦化、コルーチン、複数の索引を使う `OR`、スキップスキャン、式の索引だけで答える最適化がない。行順に依存する `group_concat` や `LIMIT` の結果も変わりうる。
- `EXPLAIN QUERY PLAN` の `id` は連番。FROM の副問い合わせやウィンドウ関数の説明文は、この実装の動きに合わせている。
- 並べ替えが必要な `LIMIT` つきの問い合わせは全行を計算する。返さない行で起きる整数のあふれなどを、本家より先に報告することがある。
- 性能だけに関わる `PRAGMA` は値を覚えて返すだけで、動作は変わらない。
- 三角関数と双曲線関数は、最下位の 1〜2 ビットが違うことがある。

**ファイル**

- 開くときに全ページをメモリーに読み、コミットのときに変わったページだけをロールバックジャーナル経由で書く。大きなファイルには向かない。
- 文と文の間はロックを持たない。書き込む直前に、ほかの接続が変更していないかを確かめ、変わっていれば `database is locked` を返す。`BEGIN IMMEDIATE` もロックを取らない。`busy_timeout` で待つこともない。
- WAL モードと `auto_vacuum` のファイルは読み取り専用。UTF-16 のファイルは開かない。
- `ATTACH` した複数のファイルへのコミットは、ファイルごとに確定する。途中で電源が落ちると片方だけ残りうる。

## 速度

`just sqlite-bench`。Intel Xeon 2.10 GHz（4 コアの仮想マシン）、10 万行、メモリー上、5 回の中央値。結果が本家と一致することも確かめている。

| 処理 | 本家 (ms) | Blood (ms) | 倍率 |
|---|---:|---:|---:|
| 行の挿入 | 35.3 | 143.8 | 4.1 |
| 小さい表の挿入 | 18.2 | 31.5 | 1.7 |
| 索引の作成 | 22.0 | 121.9 | 5.5 |
| 全件の集計 | 7.5 | 33.2 | 4.4 |
| GROUP BY | 39.5 | 73.6 | 1.9 |
| 主キーの参照 | 3.3 | 12.8 | 3.9 |
| 索引で結合 | 17.3 | 50.0 | 2.9 |
| 並べ替え | 16.7 | 42.8 | 2.6 |
| 更新 | 6.5 | 30.7 | 4.7 |
| 削除 | 6.4 | 39.0 | 6.1 |

Blood 版の時間には、JSON で要求を送って結果を受け取る分も含む。本家が文をバイトコードに直して実行するのに対し、こちらは構文木を直接たどる。

## コードを読む順番

| 段階 | ファイル |
|---|---|
| 字句と構文 | [lex](sqlite/lex.blood)、[parse](sqlite/parse.blood)、[statement](sqlite/statement.blood)、[ast](sqlite/ast.blood) |
| 名前と型の解決 | [resolve](sqlite/resolve.blood)、[select](sqlite/select.blood)、[catalog](sqlite/catalog.blood) |
| 計画 | [plan](sqlite/plan.blood)、[explain](sqlite/explain.blood) |
| 問い合わせの実行 | [query](sqlite/query.blood)、[eval](sqlite/eval.blood)、[aggregate](sqlite/aggregate.blood)、[window](sqlite/window.blood) |
| 変更の実行 | [program](sqlite/program.blood)、[write](sqlite/write.blood)、[ddl](sqlite/ddl.blood)、[alter](sqlite/alter.blood) |
| 値と関数 | [value](sqlite/value.blood)、[real](sqlite/real.blood)、[func](sqlite/func.blood)、[printf](sqlite/printf.blood)、[date](sqlite/date.blood)、[json](sqlite/json.blood) |
| 保存 | [btree](sqlite/btree.blood)、[pager](sqlite/pager.blood)、[session](sqlite/session.blood)、[disk](sqlite/disk.blood) |

[connect.blood](sqlite/connect.blood) の `Db.execute` が入口になる。[disk_tests.blood](sqlite/disk_tests.blood) は、コミットと `VACUUM` のあらゆる地点で電源を落とし、変更が全部残るか全部消えることを Blood のシミュレーターで確かめる。

## 出典とライセンス

- テストの入力は [mizchi/sqlike](https://github.com/mizchi/sqlike) から変換した。[MIT ライセンス](licenses/sqlike-MIT.txt)。
- `select1.test` は [sqllogictest](https://www.sqlite.org/sqllogictest/) のもので、CC0 を選んで使う。[取得元とハッシュ値](tests/sqlite/corpus/source.json)。
- 計画、丸め、書式化、日時、JSON などの算法は、パブリックドメインの [SQLite](https://www.sqlite.org/copyright.html) のソースに合わせた。
