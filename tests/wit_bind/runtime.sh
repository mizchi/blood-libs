#!/bin/bash
# wit-bindgen の公式の実行テストを、Rust の実装とこのリポジトリの Blood の実装のすべての組み合わせで動かす。
#
# 使い方: runtime.sh WIT_BINDGEN WORK [NAME...]
# WIT_BINDGEN は wit-bindgen のソース (v0.64.1)。NAME がなければ、runtime/ にあるものを全部動かす。
# dist/wit-bind と、PATH に wit-bindgen・wasmtime (51 以上)・wasm32-wasip2 の Rust が要る。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source=$(realpath "$1")
mkdir -p "$2"
work=$(realpath "$2")
shift 2
[ $# -gt 0 ] || set -- $(cd "$here/runtime" && ls -d */ | tr -d /)
rm -rf "$work/tests"
mkdir -p "$work/tests/lists"
# ほかのテストの Rust も、これを読み込む。
cp "$source/tests/runtime/lists/alloc.rs" "$work/tests/lists/"
for name in "$@"; do
  mkdir -p "$work/tests/$name"
  official="$source/tests/runtime/$name"
  if [ -d "$official" ]; then
    find "$official" -maxdepth 1 \( -name '*.wit' -o -name '*.rs' -o -name '*.wac' -o -name deps \) -exec cp -r {} "$work/tests/$name/" \;
  fi
  cp "$here/runtime/$name"/* "$work/tests/$name/"
done
# WORK がこのリポジトリの中にあっても、写した試験がリポジトリのパッケージに入らないようにする。
cp "$here/runtime/package.blood" "$work/"
cd "$work"
# blood.py が使うキャッシュ (cache.py を見る)。
if [ -z "${BLOOD_CACHE_DIR:-}" ]; then
  export BLOOD_CACHE_DIR=$(mktemp -d)
  trap 'rm -rf "$BLOOD_CACHE_DIR"' EXIT
fi
WIT_BIND="$here/../../dist/wit-bind" wit-bindgen test --languages rust,blood --custom "blood=$here/blood.py" --artifacts artifacts \
  --rust-wit-bindgen-path "$source/crates/guest-rust" --runner "$here/wasmtime.sh" tests
