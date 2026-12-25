"""各パッケージの README.md と CRATES.md の例を、そのままテストとして動かす。

```blood の囲み 1 つが 1 つのテストになる。`式 // => 値` と書いた行は、値が合うことも確かめる。
関数や型の定義は、行の先頭から書けばテストの外に置かれる。対象は package.blood の deps にあるもの。
```blood excerpt と書いた囲みは、抜粋なので動かさない。
"""
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "tests" / "crates"
PLACE = HERE / "examples"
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
    return "\n".join([f"namespace oracle.examples.n{number}", "", *outside, "", f'test "{title}" {{', *("    " + x for x in body), "}", ""])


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
                    (PLACE / f"n{number}_tests.blood").write_text(test_file(number, f"{path.parent.name} {title} {start}", block))
                    block = None
                elif block is not None:
                    block.append(line)
        run = subprocess.run(["blood", "test", "oracle.examples", "--engine", "native"], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = run.stdout.strip().splitlines()
        print("\n".join(lines if run.returncode else lines[-1:]))
        print(f"{number} examples")
        return run.returncode
    finally:
        shutil.rmtree(PLACE)


PORTS = re.findall(r'Dep \{ name: "(\w+)"', (HERE / "package.blood").read_text())
sys.exit(main([pathlib.Path(p).resolve() for p in sys.argv[1:]] or [*(ROOT / "pkgs" / name / "README.md" for name in PORTS), ROOT / "CRATES.md"]))
