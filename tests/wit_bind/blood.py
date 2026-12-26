#!/usr/bin/env python3
"""`wit-bindgen test --custom blood=blood.py` から呼ばれ、Blood の実装をコンポーネントにする。

環境変数 `WIT_BIND` に wit-bind の実行ファイルを、`BLOOD_CACHE_DIR` にこのテストだけが使うキャッシュの場所を、`OPT` に最適化の段階 (既定は z) を入れておく。
実装の最初の行が `//@ …` なら、残りを wit-bind の引数に加える。
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cache


def run(*words, cwd=None):
    r = subprocess.run([str(w) for w in words], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{' '.join(str(w) for w in words)}\n{r.stdout}{r.stderr}")


def build():
    source, out = Path(os.environ["SOURCE"]).resolve(), Path(os.environ["OUTPUT"]).resolve()
    work = Path(os.environ["ARTIFACTS_DIR"]).resolve() / f"{source.stem}-blood"
    shutil.rmtree(work, ignore_errors=True)
    (work / "guest").mkdir(parents=True)
    text = source.read_text()
    first = text.split("\n", 1)[0]
    extra = first[3:].split() if first.startswith("//@") else []
    wit = "".join(p.read_text() for p in source.parent.glob("*.wit"))
    world = source.stem if re.search(rf"\bworld {source.stem}\b(?!-)", wit) else source.stem.split("-")[0]
    (work / "guest" / "guest.blood").write_text(text)
    (work / "guest" / "package.blood").write_text('Package { name: "guest", version: "0.1.0", deps: [Dep { name: "guest_wit" }] }\n')
    (work / "workspace.blood").write_text('Workspace { members: ["guest", "guest_wit", "guest_glue"], toolchain: "0.0.23" }\n')
    run(os.environ["WIT_BIND"], source.parent if (source.parent / "deps").is_dir() else source.parent / "test.wit", "--out", work, "--world", world,
        "--package", "guest", "--name", "guest", "--build", "--opt", os.environ.get("OPT", "z"), *extra, cwd=work)
    shutil.copyfile(work / "guest.wasm", out)
    cache.forget(work)


if sys.argv[1] == "compile":
    build()
