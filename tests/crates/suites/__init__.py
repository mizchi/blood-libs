"""crate の群ごとの suite。各モジュールにある、下線で始まらない生成関数がそのまま 1 つの suite になる。"""
from importlib import import_module
from inspect import isgeneratorfunction

GROUPS = ["crypto", "formats", "strings", "data", "media", "web", "structures"]
ALL = [
    f for g in GROUPS for m in [import_module(f"suites.{g}")] for name, f in vars(m).items()
    if isgeneratorfunction(f) and f.__module__ == m.__name__ and not name.startswith("_")
]
# 食い違いを許す条件を持つ群は SAME = {op: (入力, Rust, Blood) -> bool} を置く。
SAME = {op: f for g in GROUPS for op, f in getattr(import_module(f"suites.{g}"), "SAME", {}).items()}
