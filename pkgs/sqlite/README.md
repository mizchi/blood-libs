# SQLite in Blood

SQLite written only in Blood 0.0.22, from parsing SQL down to the B-tree and the journal. It is based on [SQLite 3.55.0](https://www.sqlite.org/), and is checked to return the same values, types, column names and errors for the same SQL, and to be able to read and write the same file in turns with it. SQLite itself is not needed at run time. It is only used in tests, to get the right answers.

Written for [Blood](https://blood-lang.org/) 0.0.22. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood-playground).

```sh
blood pkg add github:mizchi/blood-playground@sqlite-v0.1.0 --path pkgs/sqlite --caps Fs
```

`--caps Fs` lets it read and write files.

The test input and the way of fixing incompatibilities follow [mizchi/sqlike](https://github.com/mizchi/sqlike). Blood already has another SQLite engine written purely in Blood, [bsqlite](https://github.com/anomalyco/blood/tree/dev/pkg/bsqlite). This one does not use it: it is an experiment written from scratch while reading the source of the original. If you have a real use for one, look at bsqlite first.

## Using it

```sh
just sqlite :memory: "SELECT 7 / 2, 7 / 2.0, '3' + 4"      # 3|3.5|7
just sqlite demo.db "CREATE TABLE t(id INTEGER PRIMARY KEY, name); INSERT INTO t(name) VALUES('りんご'), ('みかん')"
just sqlite --header demo.db "SELECT * FROM t WHERE name LIKE 'り%'"
just sqlite demo.db < script.sql
just sqlite demo.db "EXPLAIN QUERY PLAN SELECT * FROM t WHERE id = 1"
```

Results are separated by `|`, and NULL is left empty. It stops at the first statement that fails and exits with 1. The results of the statements before it remain. The `sqlite3` command can open `demo.db` as it is.

From Blood, use `Db`. Pass values through `?` instead of embedding them in the SQL as text.

```blood
// A file system in memory. A real program says `needs { std.sys.Fs }` instead
provide { std.sys.MemFs } {
    let db = sqlite.Db.open("/demo.db")?
    let _ = db.execute("CREATE TABLE t(id INTEGER PRIMARY KEY, name); INSERT INTO t(name) VALUES('Blood')", [])?
    let a = db.execute("SELECT id, name FROM t WHERE id > ?1", [.Int(0)])?
    // A row is a [Value]. A Value is Null / Int / Real / Text / Blob
    a.rows[0][0].to_int() // => 1
    a.rows[0][1].to_text() // => b"Blood"
}
```

Put the seed of `random()` in `db.random` and the current time in `db.now` (Unix time in milliseconds). The CLI sets both on start.

## Comparison with the original

It was compared with `sqlite3` in Python 3.13 (SQLite 3.55.0, source ID `2026-12-07 14:18:39 c63252be05c6…`). A case counts as a "match" only if all of these agree: the order of the rows, the types of the values (bit patterns for real numbers), the column names, the kind of error, `changes()`, `total_changes()` and `last_insert_rowid()`. Even if both give an error, a different kind counts as a mismatch.

| Test | What it is | Match |
|---|---|---:|
| `differential` | Differential tests of sqlike. Each case has several statements, 12,503 in all | 610 / 610 |
| `expression` | Expression tests of sqlike | 7,776 / 7,776 |
| `scalar` | Function tests of sqlike | 4,009 / 4,009 |
| `float` | Printing and rounding of real numbers, from sqlike | 528 / 528 |
| `select1` | select1 of sqllogictest (also compared with the recorded results of the original) | 1,031 / 1,031 |
| `local` | Examples that reproduce differences found in this repository. 2,533 statements in all | 102 / 102 |
| All of sqllogictest | All 622 official files, compared with the recorded results of the original | 5,939,879 / 5,939,879 |
| `features` (audit) | The feature list of sqlike. Unsupported ones count in the total | 732 / 747 |

- The 6 from `differential` to `local` run with `just sqlite-test`, which fails if even 1 case differs. There is no list of exclusions.
- sqllogictest runs with `just sqlite-logic` (about 30 seconds, and it downloads about 116 MB the first time). The 1,480,844 cases marked as being only for other databases are left out, just as when running it with the original. The Tcl tests that come with the source of the original are not run, because many of them use the internal C API.
- The fast way of running ([bulk execution](#speed)) is not used for small tables. So everything above is also run with `--batch 0` (always try it) and `--batch 0:3` (process 3 rows at a time), and the results are confirmed to be the same.
- [The file comparison](../../tests/sqlite/files.py) changes one file in turns with the original, and compares the contents and the `integrity_check` of the original. With and without bulk execution, in 12 ways each, 3,149 changes matched. Trees written in bulk are also checked by the original, with 4 different page sizes. It confirms lock conflicts, recovery from a half-written journal, and refusal of corrupt files as well. For commits to two files, it kills the process on the way and lets the other implementation recover, 40 times each, to see that never only one of the files becomes new.
- [The comparison with randomly generated SQL](../../tests/sqlite/fuzz.py) shows no difference in values for the 200 seeds of `just sqlite-test`. With a wider range of 4,000 seeds and about 230,000 statements, 242 cases differed only in the order of the rows and 1 differed in a value. A case counts as differing only in order when the SQL does not decide the order (no `ORDER BY`, rows that tie, the order in which `group_concat` joins). The difference in a value is about which of two equal values, such as `1` and `1.0`, `UNION` keeps, and it comes from the order of the rows. With some seeds the same difference appears for `GROUP BY` and `DISTINCT`. A seed is dropped as soon as a difference is found, so the statements after it are not in the count. The numbers are the same whether bulk execution is never used or always used.
- [The comparison aimed at bulk execution](../../tests/sqlite/bulk.py) makes tables whose columns have uniform types, and compared about 59,000 statements processed 3 rows at a time and about 19,000 statements on tables of up to 4,000 rows. What remained were 21 cases that differ only in the order of the rows.

These are the 15 cases that did not match in the audit.

| Group | Cases | Items |
|---|---:|---|
| Not supported (returns an error) | 8 | `CREATE VIRTUAL TABLE`, FTS5, FTS3, R-Tree, dbstat, `EXPLAIN` that prints bytecode, `PRAGMA compile_options`, `PRAGMA function_list` |
| Values that differ from build to build | 4 | `sqlite_source_id()`, `sqlite_compileoption_get()`, `sqlite_compileoption_used()`, `PRAGMA module_list` |
| The last bit of a real number | 2 | `atanh(0.5)`, `cos(1)` |
| Because of how it is tested | 1 | `:x` with no value given. Python refuses it before running it |

## How to fix an incompatibility

1. **Find a difference.** Run `just sqlite-audit`, or change the range of seeds, as in `python3 tests/sqlite/fuzz.py --seeds 1200 --start 10000`. If there is a difference, it is reduced to the statements needed to reproduce it and shown.
2. **Make it fail first.** Add the smallest example to [`local.jsonl`](../../tests/sqlite/corpus/local.jsonl) as 1 line, and see that `python3 tests/sqlite/check.py local -k NAME` fails. Do not write the expected value. The right answer is obtained every time by running the same statements on the original.
3. **Read the source of the original and fix it.** Do not add special cases to suit the example. Make SQL that cannot be fixed an error, rather than silently skipping it.
4. **Run everything.** `just check` and `just sqlite-test`, and also `just sqlite-logic` and `just sqlite-logic --batch 0` if you changed how things are executed. Do not remove existing examples, and do not make a list of accepted differences.

`check.py` narrows down the kind with names such as `differential`, and with `-k` part of an identifier or of the SQL. For `EXPLAIN QUERY PLAN`, only the text of the explanation is compared. A warning appears if the SQLite that comes with Python is not 3.55.0. The order of rows and rounding depend on the version, so for differences seen in that state, suspect the version first.

To import the tests of sqlike again, run `node tests/sqlite/import-sqlike.mjs ../sqlike` with Node.js 24 or later. [The commit they were imported from](../../tests/sqlite/corpus/source.json) is updated too.

## What is not supported, and what differs

**SQL**

- Modules for virtual tables (FTS3/4/5, R-Tree, geopoly, dbstat), loading extensions, and `EXPLAIN` that prints bytecode. All of these give an error.
- Parentheses can be nested up to 1,000 deep. The original does not count parentheses alone towards the depth.
- The order of rows in queries without `ORDER BY`. [The planner](plan.blood) is a port of the cost computation of the original and mostly agrees, but these are missing: flattening of subqueries that read ordinary tables, coroutines, `OR` that uses several indexes on an ordinary table, skip-scan, and the optimisation that answers from an index on an expression alone. Results of `group_concat` and `LIMIT` that depend on the order of rows can change as well. Because tables are read in a different order, it can also report an error (such as `bad JSON path`) for a row that the original gets by without reading.
- When a table-valued function such as `json_each` or `pragma_*` is used inside a subquery, view or CTE, and the outside puts a condition on a column such as `json` or `arg`, the condition is passed inside as an argument, as in the original ([flatten.blood](flatten.blood)). But if splitting a `UNION ALL` into its arms makes more than 60 terms in FROM, it is an error.
- Some statements that the original refuses with `no query solution`, because the arguments of a table-valued function cannot be determined, run here and return rows.
- When a schema name that does not exist is passed to an argument of `pragma_*` inside a join, it can give `unknown database` even where the original returns 0 rows.
- An invalid aggregate function in a place that the original throws away while optimising (such as the result columns of `EXISTS`) passes silently in the original, but is an error here. When a statement has several mistakes, the function named in the error can differ.
- The `id` in `EXPLAIN QUERY PLAN` is a serial number. The explanations of subqueries in FROM and of window functions follow what this implementation does.
- Queries with a `LIMIT` that need sorting compute every row. They can report things such as an integer overflow in a row that is not returned earlier than the original does.
- A `PRAGMA` that only concerns performance just remembers the value and returns it. It does not change what happens.
- A `SELECT` that fails on the way returns only the error. The original returns the rows before the failure first. That these rows are right is only confirmed by the comparison with sqllogictest, and `check.py` does not compare them.
- Trigonometric and hyperbolic functions can differ in the last 1–2 bits.

**Files**

- All pages are read into memory on opening, and on commit only the pages that changed are written, through a rollback journal. It is not suited to large files.
- What is visible inside a transaction is decided, as in the original, when each file is first read or written. The same goes for files that only triggers, `pragma_*` functions or a query in the expression of an `ATTACH` read.
- No lock is held between statements. Just before writing, it checks that no other connection has made changes, and returns `database is locked` if one has. `BEGIN IMMEDIATE` takes no lock either. There is no waiting with `busy_timeout`.
- Files in WAL mode or with `auto_vacuum` are read-only. In WAL mode the header does not tell whether there were changes, so the whole file is read again for every statement (inside a transaction, when it is first used). If there is a log that has not been written back at that point, it is an error. UTF-16 files are not opened.
- A commit to several files joined with `ATTACH` uses the same super-journal as the original, so even if it fails on the way or the power goes out, either all are new or all are as before. Each implementation can recover what the other left. However, it cannot commit if the path of the first file is longer than 500 bytes.

## Speed

`just sqlite-bench`. Intel Xeon 2.10 GHz (virtual machine with 4 cores), 100,000 rows, in memory, medians of 21 runs. The results are confirmed to match the original. It is compared with the SQLite 3.55.0 that comes with Python 3.13.

| Work | Original (ms) | Blood (ms) | Speed relative to the original |
|---|---:|---:|---:|
| Insert rows | 38.09 | 2.80 | 13.6 |
| Insert into a small table | 18.78 | 0.85 | 22.2 |
| Create an index | 23.64 | 1.46 | 16.2 |
| Aggregate all rows | 7.78 | 0.43 | 18.3 |
| GROUP BY | 42.48 | 1.73 | 24.6 |
| Look up by primary key | 3.25 | 0.29 | 11.2 |
| Join through an index | 17.28 | 0.49 | 35.0 |
| Sort | 17.98 | 1.05 | 17.1 |
| Update | 6.24 | 0.30 | 20.8 |
| Delete | 6.62 | 0.14 | 45.9 |

- Both times are measured inside the process, and cover parsing up to getting the rows of the result. The Blood version is a separate process, so the exchange of JSON with Python (about 0.3 ms per statement) is not included. `just sqlite-bench` shows the time with it as well.
- The ratios change from run to run. The lowest in 4 runs was 10.9 for "Look up by primary key". With 1,000,000 rows they were 13–138, with 10,000 rows 6–15, and with 1,000 rows 1.1–5.0.
- **For inserting, creating an index, updating and deleting in memory, this is the time before any page has been written.** Changes are only put into the copy of the columns, and are written when a statement that needs the pages comes (`BEGIN`, `PRAGMA`, row-by-row execution and so on). Writing back a table of 100,000 rows and 1 index takes about 13 ms. Including that, inserting and creating the index are about 3.6 times as fast as the original.

### Uses that do not get faster

Only statements that handle tens of thousands of rows or more at once, in columns of uniform type, become 10 times as fast. Statements that handle one row at a time, and features that bulk execution does not cover, are slower than the original. These are the results of `just sqlite-bench --mix` (medians of 9 runs).

| Work | Original (ms) | Blood (ms) | Speed relative to the original |
|---|---:|---:|---:|
| Return 100,000 rows as they are | 78.06 | 11.05 | 7.1 |
| UPDATE of 10% and INSERT of 1 row, in turns, 5 times | 32.18 | 7.05 | 4.6 |
| SELECT 1 row by primary key, 1000 times | 11.50 | 12.16 | 0.95 |
| Substring match with LIKE, 5 times | 30.41 | 32.19 | 0.94 |
| INSERT 1 row at a time, 1000 times | 14.52 | 18.94 | 0.77 |
| INSERT of 1 row and aggregation of all rows, in turns, 10 times | 57.66 | 92.02 | 0.63 |
| Sum of 100 rows through an index, 200 times | 17.50 | 27.97 | 0.63 |
| UPDATE 1 row by primary key, 1000 times | 12.06 | 20.48 | 0.59 |
| INSERT inside BEGIN, 1000 times | 10.27 | 19.73 | 0.52 |
| Correlated subquery | 57.57 | 159.95 | 0.36 |
| Window function | 77.87 | 301.42 | 0.26 |
| Remove duplicates with UNION | 11.31 | 47.86 | 0.24 |
| Scan all rows to UPDATE 1, 10 times | 46.70 | 224.27 | 0.21 |
| Aggregate a column of mixed types, 10 times | 55.31 | 290.76 | 0.19 |

For files on disk, statements that only read are about as fast as in memory (11–34 times). Writing has to write the pages and the journal within the statement, so the gap is smaller: 3.0 times for inserting, 2.5 times for creating an index, 0.85 times for updating 10% of the rows and 0.63 times for deleting (`just sqlite-bench --file`).

### Bulk execution

Row-by-row execution walks the syntax tree once per row. Bulk execution uses [the same plan](plan.blood) and processes values laid out by column, 2,048 rows at a time.

1. For a statement that scans a table of 512 rows or more, only the columns it uses are read from the pages into a copy.
2. Expressions are turned into [a sequence of column-wise instructions](lane.blood), and conditions, joins, aggregation and sorting are computed on the copy.
3. On meeting an expression it cannot handle, a column of mixed types, an integer overflow or the like, it throws away the partial result and starts again row by row. Row-by-row execution decides what the errors are and their order.
4. A write that changes 1/32 or more of a table changes the copy and then [rebuilds the B-tree from the bottom up](pile.blood). Inside a transaction and for files, the pages are written within that statement.

The copy takes extra memory. To turn it off, use `d.batch = std.u64.MAX` (with `--lines` in the CLI, `--batch off`).

## Order to read the code in

| Stage | Files |
|---|---|
| Tokens and syntax | [lex](lex.blood), [parse](parse.blood), [statement](statement.blood), [ast](ast.blood) |
| Resolving names and types | [resolve](resolve.blood), [select](select.blood), [catalog](catalog.blood) |
| Planning | [plan](plan.blood), [explain](explain.blood) |
| Running queries | [query](query.blood), [eval](eval.blood), [aggregate](aggregate.blood), [window](window.blood) |
| Bulk execution | [strip](strip.blood) (copy of the columns), [lane](lane.blood) (column-wise computation), [batch](batch.blood) (converting expressions), [drive](drive.blood) (scans and joins), [haul](haul.blood) (aggregation and sorting), [bulk](bulk.blood) (writing), [pile](pile.blood) (building the tree) |
| Making changes | [program](program.blood), [write](write.blood), [ddl](ddl.blood), [alter](alter.blood) |
| Values and functions | [value](value.blood), [real](real.blood), [func](func.blood), [printf](printf.blood), [date](date.blood), [json](json.blood) |
| Storage | [btree](btree.blood), [pager](pager.blood), [session](session.blood), [disk](disk.blood) |

`Db.execute` in [connect.blood](connect.blood) is the way in. [disk_tests.blood](disk_tests.blood) cuts the power at every point of a commit (writing one row at a time, writing in bulk, several files) and of `VACUUM`, and uses the simulator of Blood to confirm that either all changes remain or none do.

## Sources and licences

- This package is under the [MIT licence](LICENSE).
- The test input was converted from [mizchi/sqlike](https://github.com/mizchi/sqlike), under the [MIT licence](../../licenses/sqlike-MIT.txt).
- `select1.test` is from [sqllogictest](https://www.sqlite.org/sqllogictest/), used under CC0, one of the licences it offers. [Where it was obtained, and its hash](../../tests/sqlite/corpus/source.json).
- The algorithms for planning, rounding, formatting, dates and times, JSON and so on follow the source of [SQLite](https://www.sqlite.org/copyright.html), which is in the public domain.
