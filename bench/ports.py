"""Compare the three ports with the original scan or the MoonBit native libraries."""
import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import tempfile
from pathlib import Path

CASES = ("equal", "sparse", "dense", "edges", "aa", "alpha")
REPORT = Path("dist/ports-bench.json")


def copy_library(repo, src):
    if not (repo / "src/moon.pkg").exists():
        raise SystemExit(f"Missing reference checkout: {repo}")
    src.mkdir(parents=True)
    for path in (repo / "src").iterdir():
        if path.suffix in (".c", ".mbt") and not path.name.endswith(("_test.mbt", "_wbtest.mbt", "_bench.mbt")):
            shutil.copyfile(path, src / path.name)
    # The current moon CLI ignores the old package-level cc-flags. Native release uses -O2.
    pkg = (repo / "src/moon.pkg").read_text()
    (src / "moon.pkg").write_text("".join(line for line in pkg.splitlines(True) if '"cc-flags"' not in line))


def build_moon(tmp):
    """Compile the sibling libraries, including the C fast path, in isolation."""
    parent = Path(__file__).resolve().parents[2]
    src = tmp / "src"
    for name, repo in [("pixelmatch", "pixelmatch-mbt"), ("ripple", "ripple"), ("parquet", "parquet-mbt")]:
        copy_library(parent / repo, src / name)
    cmd = src / "perf"
    cmd.mkdir()
    (tmp / "moon.mod").write_text(
        'name = "mizchi/bench"\nversion = "0.0.0"\nimport { "moonbitlang/x@0.5.9" }\nsource = "src"\n')
    (cmd / "moon.pkg").write_text(
        'import { "mizchi/bench/pixelmatch", "mizchi/bench/ripple", "mizchi/bench/parquet", '
        '"moonbitlang/x/fs", "moonbitlang/core/bench", "moonbitlang/core/env" }\n'
        'pkgtype(kind: "executable")\n')
    shutil.copyfile(Path(__file__).with_suffix(".mbt"), cmd / "main.mbt")
    subprocess.run(["moon", "build", "src/perf", "--target", "native", "--release",
                    "--warn-list", "-a"], cwd=tmp, check=True)
    return tmp / "_build/native/release/build/perf/perf.exe"


def measure_moon(exe, cases, expected):
    output = subprocess.check_output([exe, *cases], text=True)
    checks, rows = [], []
    for line in output.splitlines():
        if line.startswith("verify "):
            checks.append(line)
            continue
        name, n, *times = line.split()
        if len(times) != 15 or min(map(int, times)) <= 0:
            raise ValueError(line)
        rows.append(dict(name=name, stats=dict(iters_per_sample=int(n)), batch_ns=list(map(int, times))))
    if not rows or checks != expected:
        raise AssertionError(f"count or RGBA checksum mismatch: {checks} vs {expected}")
    return rows


def measure(exe, mode, cases, threads):
    args = [exe, mode, *cases]
    env = dict(os.environ, BLOOD_THREADS=str(threads))
    output = subprocess.check_output(args, env=env, text=True)
    rows = [json.loads(line) for line in output.splitlines()]
    if not rows or any(len(row["batch_ns"]) != 15 for row in rows):
        raise ValueError("incomplete results")
    return rows


def compare_layouts(tmp, blood, args):
    """Run the same MoonBit benchmark with either channel width, then the Blood kernels."""
    moon = build_moon(tmp / "moon")
    checks = subprocess.check_output([blood, "verify", *args.cases], text=True).splitlines()
    if len(checks) != len(args.cases):
        raise AssertionError("missing reference images")
    for case, check in zip(args.cases, checks):
        expected = subprocess.check_output([blood, "rgba", case])
        if len(expected) != 1920 * 1080 * 4:
            raise AssertionError(f"unexpected RGBA size for {case}")
        for mode in ("rgba", "byte"):
            image = tmp / f"{case}-{mode}.rgba"
            result = subprocess.check_output([moon, mode, case, image], text=True).strip()
            if result != check or image.read_bytes() != expected:
                raise AssertionError(f"count or RGBA mismatch: {case} {mode}")
            image.unlink()
    print(f"{len(checks)} cases: counts and all RGBA bytes match", flush=True)

    rows = []
    modes = ["moon", "byte", "scalar", "simd", "parallel"]
    for i in range(args.rounds):
        for case, check in zip(args.cases, checks):
            print(f"round {i + 1}/{args.rounds} {case}", flush=True)
            for mode in modes:
                if mode in ("moon", "byte"):
                    batch = measure_moon(moon, ["byte", case] if mode == "byte" else [case], [check])
                else:
                    batch = measure(blood, mode, [case], args.threads)
                rows.extend(batch)
        modes.reverse()
    return rows, checks


def compare_ports(tmp, exe, args, baseline):
    rows, checks = [], []
    if args.moonbit:
        moon = build_moon(tmp)
        fixture = tmp / "case.parquet"
        fixture.write_bytes(subprocess.check_output([exe, "fixture"]))
        checks = subprocess.check_output([exe, "verify", *args.cases], text=True).splitlines()
        if len(checks) != len(args.cases):
            raise ValueError("incomplete pixelmatch verification")
    modes = [baseline, "simd", "parallel"]
    for i in range(args.rounds):
        if not args.moonbit:
            rows.extend(measure(exe, "other", [], 1))
        for mode in modes:
            print(f"round {i + 1}/{args.rounds} {mode}", flush=True)
            if mode == "moon":
                rows.extend(measure_moon(moon, ["other", fixture], []))
                rows.extend(measure_moon(moon, args.cases, checks))
            else:
                if args.moonbit and mode == "simd":
                    other = measure(exe, "other-full", [], 1)
                    for row in other:
                        row["name"] = row["name"].replace(".", ".blood.1.", 1)
                    rows.extend(other)
                rows.extend(measure(exe, mode, args.cases, args.threads))
        modes.reverse()
    return rows, checks


def summarize(rows, baseline):
    samples = {}
    for row in rows:
        n = row["stats"]["iters_per_sample"]
        samples.setdefault(row["name"], []).extend(t / n / 1000 for t in row["batch_ns"])
    print(f"operation                     median us      p25 us      p75 us    vs {baseline}")
    for name, values in sorted(samples.items()):
        med = statistics.median(values)
        q1, _, q3 = statistics.quantiles(values, method="inclusive")
        parts = name.split(".")
        speed = ""
        if len(parts) == 4:
            key = f"{parts[0]}.{baseline}.1.{parts[3]}"
            speed = f"{statistics.median(samples[key]) / med:.2f}x"
        print(f"{name:28s} {med:10.2f}  {q1:10.2f}  {q3:10.2f}  {speed:>11s}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--threads", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--cases", nargs="+", choices=CASES, default=CASES)
    reference = parser.add_mutually_exclusive_group()
    reference.add_argument("--moonbit", action="store_true", help="compare with MoonBit native")
    reference.add_argument("--moonbit-byte", action="store_true", help="compare Int32 and Byte pixelmatch with Blood")
    args = parser.parse_args()
    if args.rounds < 1 or not 1 <= args.threads <= 4096:
        parser.error("rounds must be positive and threads must be in 1..4096")
    cpu = (subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
           if platform.system() == "Darwin" else platform.machine())
    version = subprocess.check_output(["blood", "--version"], text=True).strip()
    print(cpu, platform.platform(), version, flush=True)
    extra = {}
    baseline = "byte" if args.moonbit_byte else "moon" if args.moonbit else "scalar"
    report = {"moon": REPORT.with_name("ports-moonbit.json"),
              "byte": REPORT.with_name("pixelmatch-byte.json"), "scalar": REPORT}[baseline]
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "ports"
        subprocess.run(["blood", "build", "blood_libs.ports.main", "--release",
                        "--opt", "3", "-o", exe], check=True)
        if args.moonbit or args.moonbit_byte:
            extra["moon"] = subprocess.check_output(["moon", "version", "--all"], text=True)
        if args.moonbit_byte:
            rows, checks = compare_layouts(Path(tmp), exe, args)
        else:
            rows, checks = compare_ports(Path(tmp), exe, args, baseline)
        if checks:
            extra["checks"] = checks
    report.parent.mkdir(exist_ok=True)
    report.write_text(json.dumps(dict(cpu=cpu, os=platform.platform(), blood=version,
                                      options=vars(args), samples=rows, **extra), indent=2) + "\n")
    summarize(rows, baseline)
    print(report)


if __name__ == "__main__":
    main()
