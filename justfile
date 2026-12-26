set positional-arguments

run *args:
    blood run -- "$@"

ripple:
    blood run blood_libs.ripple.main

pixelmatch *args:
    blood run --release blood_libs.pixelmatch.main -- "$@"

png *args:
    blood run --release blood_libs.png.main -- "$@"

png-test:
    BLOOD_NO_VERDICT_CACHE=1 blood test -k PNG --engine native
    python3 bench/png.py

png-bench *args:
    python3 bench/png.py --bench "$@"

parquet *args:
    blood run blood_libs.parquet.main -- "$@"

ports-test:
    BLOOD_NO_VERDICT_CACHE=1 blood test -k Ripple --engine native
    BLOOD_NO_VERDICT_CACHE=1 blood test -k Pixelmatch --engine native
    BLOOD_NO_VERDICT_CACHE=1 blood test -k Parquet --engine native
    python3 tests/ports/check.py

crates-test:
    BLOOD_NO_VERDICT_CACHE=1 blood test pkgs
    python3 tests/crates/examples.py
    python3 tests/crates/check.py
    python3 bench/crates.py --check 1000

crates-tables *args:
    cd tests/crates && cargo run --release --locked --bin tables -- "$@"

# 移植と元の crate の速さを、出力が同じことを確かめながら比べる
crates-bench *args:
    python3 bench/crates.py "$@"

ports-bench *args:
    python3 bench/ports.py "$@"

physics-demo *args:
    blood run --release blood_libs.physdemo.main -- "$@"

physics-test:
    BLOOD_NO_VERDICT_CACHE=1 blood test pkgs/sand --engine native
    BLOOD_NO_VERDICT_CACHE=1 blood test pkgs/rigid --engine native

physics-bench *args:
    python3 bench/physics.py "$@"

sqlite *args:
    blood run --release blood_libs.sqlite.main -- "$@"

# 本家 SQLite (Python の sqlite3) との差分テスト。差が 1 件でもあれば失敗する。
sqlite-test:
    BLOOD_NO_VERDICT_CACHE=1 blood test -k 'sqlite:' --engine native
    python3 tests/sqlite/check.py
    python3 tests/sqlite/check.py --bin dist/sqlite --batch 0:3
    python3 tests/sqlite/files.py --bin dist/sqlite
    python3 tests/sqlite/files.py --bin dist/sqlite --batch 0
    python3 tests/sqlite/fuzz.py --bin dist/sqlite
    python3 tests/sqlite/fuzz.py --bin dist/sqlite --batch 0:3
    python3 tests/sqlite/bulk.py --bin dist/sqlite

# 公式の sqllogictest 全ファイル。初回だけ約 116 MB を取得する。
sqlite-logic *args:
    python3 tests/sqlite/logic.py "$@"

# 未対応の機能も含めた監査。件数を報告するだけで、差があっても失敗しない。
sqlite-audit *args:
    python3 tests/sqlite/check.py features --report dist/sqlite-audit.json "$@"

sqlite-bench *args:
    python3 bench/sqlite.py "$@"

plan *args:
    blood run blood_libs.plan.main -- "$@"

kv *args:
    blood run blood_libs.kv.main -- "$@"

flat *args:
    blood run blood_libs.snapshot.main -- "$@"

flat-derive:
    blood show snapshot.Entry snapshot.Snapshot --expanded | sed -n '/^impl flatbuffers\.FlatBuffers /,/^}/p'

flat-schema:
    schema=$(blood run blood_libs.snapshot.main -- schema) && printf '%s\n' "$schema" > examples/snapshot.fbs

flat-test:
    BLOOD_NO_VERDICT_CACHE=1 blood test pkgs/snapshot/flat_snapshot_tests.blood --engine native
    python3 tests/flat_interop.py

flat-bench:
    python3 bench/compare.py

# docs/using-blood.md の表
habits-bench *args:
    blood bench bench/habits.blood "$@"

kv-diff *args:
    blood run blood_libs.kv.diff.main -- "$@"

kv-derive:
    blood show blood_libs.kv.diff.Diff --expanded

kv-linear:
    #!/usr/bin/env python3
    import json, shutil, subprocess, tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'package.blood').write_text('Package { name: "kv_store" }\n')
        for src in ['kv.blood', 'kv_compact.blood', 'kv_wal.blood']:
            shutil.copy(Path('pkgs/kv_store') / src, root)
        shutil.copy('examples/linear.blood.fail', root / 'linear_tests.blood')
        result = subprocess.run(['blood', 'check', '--all-errors', '--json'], cwd=root, stdout=subprocess.PIPE)
        diagnostics = json.loads(result.stdout)['diagnostics']
        expected = {'forgotten close': 'linear_not_consumed', 'double close': 'use_after_move', 'forgotten join': 'linear_not_consumed'}
        for error in diagnostics:
            print(error.splitlines()[0])
        if result.returncode == 0 or len(diagnostics) != len(expected) or not all(
            any(name in error and code in error for error in diagnostics) for name, code in expected.items()
        ):
            raise SystemExit('想定した 3 件のコンパイルエラーが揃いませんでした')

kv-model:
    BLOOD_NO_VERDICT_CACHE=1 blood test -k 'KV model' --show-output

kv-crash:
    blood test -k 'WAL crash' --seeds 256
    blood test -k 'compact survives cuts'

wasm: (_build-wasm "kv")

model-wasm: (_build-wasm "checker")

model-web port="8765": model-wasm
    python3 -m http.server "{{port}}" --bind 127.0.0.1 --directory web

model-test: model-wasm
    wasm-tools validate web/checker.wasm
    pnpm --dir .e2e exec playwright test

# 明示したツールチェーンを優先し、macOS では Apple Clang を避ける。
_build-wasm name:
    #!/usr/bin/env bash
    set -eu
    if [[ $(uname -s) == Darwin ]] && command -v brew >/dev/null; then
        prefix=$(brew --prefix)
        if [[ -z ${BLOOD_CC:-} && -x "$prefix/opt/llvm/bin/clang" ]]; then
            export BLOOD_CC="$prefix/opt/llvm/bin/clang"
        fi
        if [[ -z ${BLOOD_WASM_LD:-} && -x "$prefix/opt/lld/bin/wasm-ld" ]]; then
            export BLOOD_WASM_LD="$prefix/opt/lld/bin/wasm-ld"
        fi
    fi
    if [[ -z ${BLOOD_WASM_LD:-} ]] && ! command -v wasm-ld >/dev/null && command -v rustup >/dev/null; then
        if dir=$(rustup run stable rustc --print target-libdir 2>/dev/null) && [[ -x "$dir/../bin/gcc-ld/wasm-ld" ]]; then
            export BLOOD_WASM_LD="$dir/../bin/gcc-ld/wasm-ld"
        fi
    fi
    if [[ "$1" == checker ]]; then
        blood build wal_model --emit cdylib --target wasm32-unknown-unknown --release --opt z --lto full -o web/checker.wasm
    else
        mkdir -p dist
        blood build blood_libs.kv.wasm.main --target wasm32-wasip1 --release --opt z --lto full -o dist/kv.wasm
    fi

wasm-demo: wasm
    wasmtime dist/kv.wasm < examples/kv.json

wasm-test: wasm
    #!/usr/bin/env bash
    set -eu
    wasm-tools validate dist/kv.wasm
    native=$(blood run blood_libs.kv.wasm.main < examples/kv.json)
    wasm=$(wasmtime dist/kv.wasm < examples/kv.json)
    test "$native" = "$wasm"
    wal=$(mktemp)
    trap 'rm -f "$wal"' EXIT
    blood run blood_libs.kv.main -- --db "$wal" put language '日本語' >/dev/null
    test "$(wasmtime dist/kv.wasm < "$wal")" = '{"language":"日本語"}'
    echo "WASI とネイティブの出力が一致し、WAL の読み込みに成功しました"

# Wasm ランタイム（pkgs/wasm/README.md）。
wasm-rt *args:
    blood run --release blood_libs.wasm.main -- "$@"

wasm-rt-test:
    #!/usr/bin/env bash
    set -euo pipefail
    BLOOD_NO_VERDICT_CACHE=1 blood test -k Wasm --engine native
    tools=$(mktemp -d)
    trap 'rm -rf "$tools"' EXIT
    blood build blood_libs.wasm.wast.main --release -o "$tools/wast"
    blood build blood_libs.wasm.main --release -o "$tools/wasm"
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast"
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --strict
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --ordered
    python3 tests/wasm/arithmetic.py --quiet --tool "$tools/wast"
    python3 tests/wasm/loops.py --quiet --tool "$tools/wast"
    python3 tests/wasm/lanes.py --quiet --tool "$tools/wast"
    python3 tests/wasm/bulk.py --wasm "$tools/wasm"
    python3 tests/wasm/tiers.py --wasm "$tools/wasm"
    python3 tests/wasm/wasi.py --wasm "$tools/wasm"
    case "$(uname -sm)" in
        "Linux x86_64") first=--quick ;;
        "Linux aarch64" | "Darwin arm64") first=--run ;;
        *) exit ;;
    esac
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --fast --opt 0
    python3 tests/wasm/arithmetic.py --quiet --tool "$tools/wast" --fast --opt 0
    python3 tests/wasm/loops.py --quiet --tool "$tools/wast" --fast --opt 0
    python3 tests/wasm/lanes.py --quiet --tool "$tools/wast" --fast --opt 0
    python3 tests/wasm/wasi.py --wasm "$tools/wasm" $first
    [ "$first" = --quick ] || exit 0
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --count --opt 0
    python3 tests/wasm/wasi.py --wasm "$tools/wasm" --count
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --mixed odd
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --mixed even
    python3 tests/wasm/wasi.py --wasm "$tools/wasm" --mixed

# x86-64 の Linux で、AArch64 の機械語をエミュレーターで試す
wasm-rt-test-arm:
    #!/usr/bin/env bash
    set -euo pipefail
    tools=$(mktemp -d)
    trap 'rm -rf "$tools"' EXIT
    blood build blood_libs.wasm.wast.main --release -o "$tools/wast"
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --arm --opt 0
    python3 tests/wasm/spec.py --quiet --tool "$tools/wast" --arm --opt 0 --fast
    python3 tests/wasm/arithmetic.py --quiet --tool "$tools/wast" --arm --opt 0 --fast
    python3 tests/wasm/loops.py --quiet --tool "$tools/wast" --arm --opt 0 --fast
    python3 tests/wasm/lanes.py --quiet --tool "$tools/wast" --arm --opt 0 --fast
    python3 tests/wasm/lanes.py --quiet --tool "$tools/wast" --arm

wasm-rt-bench *args:
    python3 bench/wasm.py "$@"

wasm-rt-bench-async *args:
    python3 bench/wasm_async.py "$@"

# Blood の公開関数を JavaScript から呼ぶための接着コード（pkgs/wasm_bind/README.md）。
wasm-bind *args:
    blood run --release blood_libs.wasm_bind.main -- "$@"

wasm-bind-test:
    python3 tests/wasm_bind/check.py
    python3 tests/wasm_bind/declarations.py dist/wasm-bind
    python3 tests/wasm_bind/packages.py

wasm-bind-bench *args:
    python3 bench/wasm_bind/run.py "$@"

# .wasm の大きさを、標準ライブラリを書き換える前と後で比べる（docs/blood-wasm-size.md）。
wasm-size *args:
    python3 bench/wasm_size/run.py "$@"

# WIT から Blood の型と接着コードを作り、WebAssembly のコンポーネントにする（pkgs/wit_bind/README.md）。
wit-bind *args:
    blood run --release blood_libs.wit_bind.main -- "$@"

wit-bind-test *wasi:
    blood test -k wit_bind
    blood build blood_libs.wit_bind.main --release -o dist/wit-bind
    python3 tests/wit_bind/readme.py dist/wit-bind dist/wit-bind-readme "$@"

# wit-bindgen と wasm-tools のソースにある試験を通す。用意するものは tests/wit_bind/official.sh を見る。
wit-bind-test-official wit_bindgen wasm_tools:
    blood build blood_libs.wit_bind.main --release -o dist/wit-bind
    tests/wit_bind/official.sh "$1" "$2" dist/wit-bind-official

wit-bind-bench *args:
    blood build blood_libs.wit_bind.main --release -o dist/wit-bind
    python3 bench/wit_bind/run.py "$@"

# 公開用のタグ。引数なしでは前の公開からの変化を示すだけで、--bump で版を上げ、--push でタグを付ける。
tags *args:
    python3 tools/tags.py "$@"

test:
    blood test

check:
    blood check
    blood lint
