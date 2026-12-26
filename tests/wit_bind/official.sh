#!/bin/bash
# wit-bindgen と wasm-tools の公式の試験を、このリポジトリの wit-bind に通す。
#
# 使い方: official.sh WIT_BINDGEN WASM_TOOLS WORK
#   git clone --depth 1 --recurse-submodules --shallow-submodules -b v0.64.1 https://github.com/bytecodealliance/wit-bindgen
#   git clone --depth 1 -b v1.264.0 https://github.com/bytecodealliance/wasm-tools
# dist/wit-bind と、PATH に wit-bindgen (0.64.1)・wasm-tools・wasmtime (51 以上)・wasm32-wasip2 の Rust が要る。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tool="$here/../../dist/wit-bind"
bindgen=$(realpath "$1")
tools=$(realpath "$2")
mkdir -p "$3"
work=$(realpath "$3")
# どの試験も同じキャッシュを使う (cache.py を見る)。
export BLOOD_CACHE_DIR=$(mktemp -d)
trap 'rm -rf "$BLOOD_CACHE_DIR"' EXIT
python3 "$here/wit.py" "$tool" "$tools" --wasm-tools wasm-tools "$bindgen"/tests/codegen "$bindgen"/tests/runtime
python3 "$here/codegen.py" "$tool" "$work/gen" "$bindgen"/tests/codegen/*
python3 "$here/build.py" "$tool" "$work/gen"
"$here/runtime.sh" "$bindgen" "$work/runtime"
