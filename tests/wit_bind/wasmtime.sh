#!/bin/sh
# `wit-bindgen test --runner` に渡す。Rust のテストはフラグを自分で指定するが、Blood の方からは指定できないので、使うものを全部加える。
exec "${WASMTIME:-wasmtime}" -W component-model-async -W component-model-error-context -W component-model-map \
    -W component-model-accessors -W component-model-fixed-length-lists -W component-model-implements "$@"
