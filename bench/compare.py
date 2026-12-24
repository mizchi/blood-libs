"""Native in-memory benchmarks. Run from the package root with just flat-bench."""

import json
import os
import platform
import shutil
import statistics
import subprocess
import tempfile
from pathlib import Path

CASES = [(1000, 64), (10000, 64), (1000, 1024)]
REPORT = Path("dist/flat-bench.json")


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def build(root):
    flatc = os.environ.get("FLATC") or shutil.which("flatc") or ".blood/tools/flatc"
    if not shutil.which(flatc):
        raise SystemExit("flatc と同じバージョンの C++ ヘッダーが必要です")
    compiler = os.environ.get("CXX", "c++")
    binary = Path(shutil.which(flatc)).resolve()
    local = binary.parent / "include"
    include = os.environ.get("FLATBUFFERS_INCLUDE") or (
        local if (local / "flatbuffers").exists() else binary.parent.parent / "include"
    )
    schema = root / "snapshot.fbs"
    schema.write_bytes(subprocess.check_output(["blood", "run", "playground.snapshot.main", "--", "schema"]))
    # Generate LookupByKey separately so Pack still preserves the input order.
    index = root / "index.fbs"
    index.write_text(schema.read_text().replace("namespace Playground.KV;", "namespace Index.KV;")
                     .replace("key:string (required);", "key:string (key);"))
    run(flatc, "--cpp", "--gen-object-api", "--gen-compare", "-o", root, schema, index)
    run(compiler, "-std=c++17", "-O3", "-DNDEBUG", "-I", include, "-I", root,
        "bench/flat.cpp", "-o", root / "cpp")
    run("blood", "build", "playground.snapshot.bench.main", "--release", "--opt", "3", "-o", root / "blood")
    return {
        "cpu": run("sysctl", "-n", "machdep.cpu.brand_string") if platform.system() == "Darwin" else platform.machine(),
        "os": platform.platform(),
        "blood": run("blood", "--version"),
        "cpp": run(compiler, "--version").splitlines()[0],
        "flatc": run(flatc, "--version"),
    }


def fixture(count, width):
    entries = [{"key": f"k{i:07d}", "value": "x" * (width - 8) + f"v{i:07d}"} for i in range(count)]
    return json.dumps({"revision": 4294967297, "entries": entries}, separators=(",", ":"))


def compare(root, count, width):
    source = root / "input.json"
    binary = root / "input.bkvs"
    source.write_text(fixture(count, width), encoding="ascii")
    sizes = {"json": source.stat().st_size}
    samples, allocs = {}, {}

    def record(name, iterations, batches):
        if len(batches) != 15 or min(batches) <= 0:
            raise ValueError(name)
        samples.setdefault(name, []).extend(ns / iterations for ns in batches)

    # Only use the common buffer after Blood has written it. Counterbalance the order.
    for impl in ["blood", "cpp", "cpp", "blood"] * 2:
        if impl == "blood":
            for line in run(root / "blood", source, binary).splitlines():
                row = json.loads(line)
                name, stats = row["name"], row["stats"]
                record(name, stats["iters_per_sample"], row["batch_ns"])
                allocs[name] = stats["allocs_per_iter"]
            sizes["flat"] = binary.stat().st_size
        else:
            lines = run(root / "cpp", binary).splitlines()
            sizes["cpp"] = int(lines[0].split()[1])
            for line in lines[1:]:
                name, iterations, *batches = line.split()
                record(name, int(iterations), list(map(int, batches)))

    print(f"\n{count:,} entries, 8 B keys, {width} B values")
    print("operation           median us     p25 us     p75 us   allocs/op")
    for name, values in sorted(samples.items()):
        if len(values) != 60:
            raise ValueError(name)
        q1, median, q3 = statistics.quantiles(values, method="inclusive")
        allocations = f"{allocs[name]:.1f}" if name in allocs else "-"
        print(f"{name:18s} {median / 1000:10.4f} {q1 / 1000:10.4f} {q3 / 1000:10.4f} {allocations:>10s}")
    print("bytes", sizes, flush=True)
    return {"entries": count, "value_bytes": width, "sizes": sizes, "ns_per_op": samples, "allocs_per_op": allocs}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        environment = build(root)
        print(environment, flush=True)
        results = [compare(root, count, width) for count, width in CASES]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps({"environment": environment, "cases": results}, indent=2) + "\n")
    print(f"Raw samples: {REPORT}")
