"""Run the sibling MoonBit implementations in temporary workspaces."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


FIXTURES = ROOT.parent / "parquet-mbt/fixtures/apache-parquet-testing/data"


def original(tmp, repo, name):
    src = ROOT.parent / repo / "src"
    if not (src / "moon.pkg").exists():
        raise SystemExit(f"Missing reference checkout: {src}")
    work = tmp / name
    work.mkdir()
    (work / "moon.mod").write_text(f'name = "mizchi/{name}"\nversion = "0.0.0"\n')
    for p in src.iterdir():
        if p.is_file() and (p.name == "moon.pkg" or p.suffix in (".mbt", ".c")):
            if not p.name.endswith(("_test.mbt", "_wbtest.mbt", "_bench.mbt")):
                shutil.copyfile(p, work / p.name)
    # The JS backends use neither the native file adapter nor C compiler flags.
    pkg = work / "moon.pkg"
    pkg.write_text("".join(line for line in pkg.read_text().splitlines(True)
                           if "moonbitlang/x/fs" not in line and '"cc-flags"' not in line))
    if name == "parquet":
        for fixture in FIXTURES.glob("*.parquet"):
            shutil.copyfile(fixture, work / fixture.name)
    cmd = work / "oracle"
    cmd.mkdir()
    (cmd / "moon.pkg").write_text(f'import {{ "mizchi/{name}" }}\npkgtype(kind: "executable")\n')
    shutil.copyfile(HERE / f"{name}.mbt", cmd / "main.mbt")
    return subprocess.check_output(["moon", "run", "oracle", "--target", "js", "--warn-list", "-a"], cwd=work)


def ripple(tmp):
    expected = original(tmp, "ripple", "ripple")
    actual = subprocess.check_output(["blood", "run", "playground.ripple.demo.main"], cwd=ROOT)
    if actual != expected:
        raise AssertionError((actual, expected))
    print("ripple: MoonBit matches 7 results and query execution counts")


def build(tmp, name):
    exe = tmp / (name + "-blood")
    subprocess.run(["blood", "build", "playground." + name + ".main", "--release",
                    "--opt", "3", "-o", exe], cwd=ROOT, check=True)
    return exe


def pixelmatch(tmp):
    lines = iter(original(tmp, "pixelmatch-mbt", "pixelmatch").decode().splitlines())
    exe = build(tmp, "pixelmatch")
    options = [{}, {"include_aa": True, "diff_mask": True, "threshold": 0.0},
               {"alpha": 0.7, "threshold": 0.23, "diff_color_alt": {"r": 5, "g": 50, "b": 250}}]
    cases = 0
    for dims in lines:
        a, b = tmp / "a.rgba", tmp / "b.rgba"
        for path in (a, b):
            path.write_bytes(bytes(map(int, next(lines).split(","))))
        for cfg in options:
            command = [exe, *dims.split(), a, b, json.dumps(cfg)]
            expected = int(next(lines))
            rgba = bytes(map(int, next(lines).split(",")))
            actual = int(subprocess.check_output(command))
            image = subprocess.check_output([*command, "--diff"])
            if (actual, image) != (expected, rgba):
                raise AssertionError((dims, cfg, actual, expected, image[:24], rgba[:24]))
            cases += 1
    assert cases == 18
    print(f"pixelmatch: MoonBit matches {cases} counts and RGBA buffers")


def parquet(tmp):
    expected = {}
    for row in original(tmp, "parquet-mbt", "parquet").decode().splitlines():
        name, key, values = row.split("\t")
        expected.setdefault(name, {})[key] = json.loads("[" + values + "]")
    exe = build(tmp, "parquet")
    cells = columns = 0
    for name, fields in expected.items():
        path = FIXTURES / (name + ".parquet")
        schema = json.loads(subprocess.check_output([exe, path]))
        keys = [c["name"] for c in schema["columns"] if c["physical"] in (1, 2)]
        assert keys == list(fields), (name, keys, list(fields))
        result = subprocess.check_output([exe, path, *keys])
        actual = [json.loads(line) for line in result.splitlines()]
        assert [col["name"] for col in actual] == keys
        for col in actual:
            key, values = col["name"], col["values"]
            assert len(values) == schema["rows"] and values == fields[key], (name, key)
            columns += 1
            cells += len(values)
    assert len(expected) == 6 and columns == 95 and cells == 16050
    print(f"parquet: MoonBit matches {columns} columns and {cells} values including nulls")
    if shutil.which("duckdb"):
        duckdb_roundtrip(tmp, exe)
    else:
        print("parquet: DuckDB CLI not found, skipping interop")


def duckdb_roundtrip(tmp, exe):
    def query(sql):
        return subprocess.check_output(["duckdb", "-json", "-c", sql], cwd=tmp)

    sample = ROOT / "examples/columns.json"
    (tmp / "blood.parquet").write_bytes(subprocess.check_output([exe, "encode", sample]))
    rows = json.loads(query("select * from 'blood.parquet' order by id"))
    columns = json.loads(sample.read_text())
    assert list(rows[0]) == [col["name"] for col in columns]
    for col in columns:
        assert [row[col["name"]] for row in rows] == col["values"]

    expected = {"id": list(range(6000)),
                "y": [None if i % 3 == 0 else i * 1234 for i in range(6000)],
                "num": [i % 10 for i in range(6000)]}
    for codec in ("snappy", "zstd"):
        for version in ("v1", "v2"):
            path = tmp / f"{codec}-{version}.parquet"
            query(f"""copy (select i::int as id, if(i%3=0,null,i*1234)::bigint as y,
                             (i%10)::int as num from range(6000) t(i))
                       to '{path.name}' (format parquet, compression {codec},
                       row_group_size 2048, parquet_version {version})""")
            result = subprocess.check_output([exe, path, *expected])
            assert [json.loads(line) for line in result.splitlines()] == [
                dict(name=name, values=values) for name, values in expected.items()], (codec, version)
    print("parquet: DuckDB read Blood output, Blood matched 2 × 6000 Snappy and 2 × 6000 Zstd rows")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        for fn in [ripple, pixelmatch, parquet]:
            if not sys.argv[1:] or fn.__name__ in sys.argv[1:]:
                fn(Path(directory))
