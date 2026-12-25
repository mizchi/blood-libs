"""crates/notes/*.md と crates/*/README.md の例を、そのままテストとして動かす。

```blood の囲み 1 つが 1 つのテストになる。`式 // => 値` と書いた行は、値が合うことも確かめる。
関数や型の定義は、行の先頭から書けばテストの外に置かれる。
"""
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PLACE = ROOT / "crates" / "notes" / "run"
OUTSIDE = re.compile(r"(priv|pub|fn|impl|struct|enum|trait|const|@)\b|@")


def test_file(number, title, lines):
    outside, body, depth = [], [], 0
    for line in lines:
        if depth or OUTSIDE.match(line):
            outside.append(line)
            depth += line.count("{") - line.count("}")
            continue
        found = re.match(r"(\s*)(?:let (\w+)(?:: [^=]+)? = )?(.*?)\s*// => (.*)$", line)
        if found:
            indent, name, expression, value = found.groups()
            if name:
                body.append(line)
            body.append(f"{indent}assert {name or expression} == {value}")
        else:
            body.append(line)
    return "\n".join([f"namespace playground.notes.n{number}", "", *outside, "", f'test "{title}" {{', *("    " + x for x in body), "}", ""])


def main(paths):
    shutil.rmtree(PLACE, ignore_errors=True)
    PLACE.mkdir()
    try:
        number = 0
        for path in paths:
            title, block = path.stem, None
            for at, line in enumerate(path.read_text().splitlines(), 1):
                if block is None and line.startswith("#"):
                    title = re.sub(r"[^\w .-]", "", line.lstrip("# ")).split(" ")[0]
                elif line == "```blood":
                    block, start = [], at
                elif line == "```" and block is not None:
                    number += 1
                    (PLACE / f"n{number}_tests.blood").write_text(test_file(number, f"{path.stem} {title} {start}", block))
                    block = None
                elif block is not None:
                    block.append(line)
        run = subprocess.run(["blood", "test", "playground.notes", "--engine", "native"], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = run.stdout.strip().splitlines()
        print("\n".join(lines if run.returncode else lines[-1:]))
        print(f"{number} examples")
        return run.returncode
    finally:
        shutil.rmtree(PLACE)


sys.exit(main([pathlib.Path(p).resolve() for p in sys.argv[1:]] or sorted([*(ROOT / "crates" / "notes").glob("*.md"), *(ROOT / "crates").glob("*/README.md")])))
