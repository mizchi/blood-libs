# crates.io の上位 crate を Blood に移植する

crates.io の上位を順に見て、Blood 0.0.22 の `std` にも公式の `pkg/*` にもないものを [`crates/`](crates) に移植した。実行時に Rust は不要。元の crate との比較にだけ使う。

- [順位と選び方](#順位と選び方)
- [移植した crate](#移植した-crate)
- [Blood にあるので移植しなかった crate](#blood-にあるので移植しなかった-crate)
- [まだない crate](#まだない-crate)
- [元の crate と比べる](#元の-crate-と比べる)

使い方と、元の crate との違いは分野ごとの文書にある。例はどれもテストとして動く。

<!-- notes -->

## 順位と選び方

順位は 2026-12-24 時点の、最近 90 日のダウンロード数によるもの(crates.io の `sort=recent-downloads`)。1〜1000 位を上から見て、次に 1001〜3000 位から足した。

外したのは次のもの。

- `std` か `pkg/*` に同じ機能があるもの([一覧](#blood-にあるので移植しなかった-crate))
- Rust の言語やコンパイラーのためのもの(`syn`、`thiserror`、`pin-project` など)
- OS や C ライブラリーへの橋渡し(`libc`、`windows-sys`、`openssl-sys`、`objc2` など)
- 通信先のサービスや大きな実行環境に結び付いたもの(`aws-sdk-*`、`tokio`、`wasmparser` など)

移植は API の写しではない。引数の既定値、`fails`、スライスと関数を使う、Blood の書き方に合わせた。モジュール名は `playground.<ファイル名>`。

## 移植した crate

<!-- table -->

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

<!-- rest -->
