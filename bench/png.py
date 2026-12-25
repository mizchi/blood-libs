"""Cross-check the PNG port against mizchi/image and benchmark native codecs."""
import argparse
import json
import os
import random
from pathlib import Path
import shutil
import statistics
import struct
import subprocess as sp
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def build_moon(tmp):
    project = tmp / "moon"
    src = project / "src"
    src.mkdir(parents=True)
    (project / "moon.mod").write_text(
        'name = "mizchi/pngbench"\nversion = "0.0.0"\nsource = "src"\n'
        'import { "mizchi/image@0.5.0", "mizchi/zlib@0.4.12", "moonbitlang/x@0.5.10" }\n')
    (src / "moon.pkg").write_text(
        'import { "mizchi/image", "moonbitlang/core/bench", "moonbitlang/core/env", "moonbitlang/x/fs" }\n'
        'pkgtype(kind: "executable")\n')
    shutil.copyfile(Path(__file__).with_suffix(".mbt"), src / "main.mbt")
    sp.run(["moon", "build", "--release", "--target", "native"], cwd=project, check=True)
    return project / "_build/native/release/build/pngbench.exe"


def build(tmp, bench):
    moon = build_moon(tmp)
    blood = tmp / "png"
    def compile_blood(entry, target):
        sp.run(["blood", "build", f"blood_libs.{entry}.main", "--release", "--opt", "3", "-o", target],
               check=True, cwd=ROOT)
    compile_blood("png", blood)
    if bench:
        compile_blood("pngbench", tmp / "bench")
    libpng = tmp / "libpng"
    flags = sp.check_output(["pkg-config", "--cflags", "--libs", "libpng"], text=True).split()
    sp.run(["cc", "-O3", Path(__file__).with_suffix(".c"), *flags, "-o", libpng], check=True)
    return blood, moon, libpng


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def fixture(w, h, rows, *, color=6, split=False, extra=b""):
    header = struct.pack(">IIBBBBB", w, h, 8, color, 0, 0, 0)
    stream = zlib.compress(rows)
    parts = [stream[:1], b"", stream[1:-2], stream[-2:]] if split else [stream]
    return (SIGNATURE + chunk(b"IHDR", header) + extra +
            b"".join(chunk(b"IDAT", part) for part in parts) + chunk(b"IEND", b""))


def scanlines(png):
    blocks = []
    pos = len(SIGNATURE)
    while pos < len(png):
        n, tag = struct.unpack_from(">I4s", png, pos)
        if tag == b"IDAT":
            blocks.append(png[pos+8:pos+8+n])
        pos += 12+n
    return zlib.decompress(b"".join(blocks))


def verify(tmp, tools, source):
    blood, moon, libpng = tools
    w, h = struct.unpack_from(">II", source, 16)
    path = tmp / "source.png"
    path.write_bytes(source)
    raw, encoded = tmp / "input.rgba", tmp / "blood.png"
    pixels = sp.check_output([blood, "decode", path])
    assert len(pixels) == w*h*4
    raw.write_bytes(pixels)
    encoded.write_bytes(sp.check_output([blood, "encode", str(w), str(h), raw]))
    sizes = {"blood": encoded.stat().st_size}
    baseline = scanlines(encoded.read_bytes())
    variant = tmp / "variant.png"
    for mode in ["fast", "standard"]:
        variant.write_bytes(sp.check_output([blood, "encode", str(w), str(h), raw, "--" + mode]))
        assert scanlines(variant.read_bytes()) == baseline, mode
        assert sp.check_output([blood, "decode", variant]) == pixels, mode
        sizes["blood." + mode] = variant.stat().st_size
    for name, exe in [("moon", moon), ("libpng", libpng)]:
        decoded, output = tmp / (name + ".rgba"), tmp / (name + ".png")
        sp.run([exe, "convert", path, decoded, output], check=True)
        assert decoded.read_bytes() == pixels, name
        assert sp.check_output([blood, "decode", output]) == pixels, name
        sizes[name] = output.stat().st_size
        if name == "moon":
            assert baseline == scanlines(output.read_bytes()), "adaptive filter mismatch"
        sp.run([exe, "convert", encoded, decoded, output], check=True)
        assert decoded.read_bytes() == pixels, name
    return sizes


def check(tmp, tools):
    blood = tools[0]
    # Treat these as *filtered* bytes. The two external decoders independently
    # reconstruct the inputs, exercising all predictors and arbitrary IDAT cuts.
    for w in [1, 3, 4, 5, 15, 16, 17, 65, 513]:
        h = 139 if w == 513 else 11
        rows = b"".join(bytes([y % 5]) + bytes((x*17 + x*y + y**3) % 256 for x in range(w*4))
                        for y in range(h))
        verify(tmp, tools, fixture(w, h, rows, split=True, extra=chunk(b"tEXt", b"key\0value")))

    # Successive Paeth rows straddle the SIMD cutoff, the leading and trailing
    # triangles, row group boundaries, and a change of filter.
    rng = random.Random(17)
    for w, h in [(7, 5), (8, 5), (9, 9), (19, 13), (127, 55)]:
        rows = b"".join(bytes([2 if y % 13 == 1 else 4]) + rng.randbytes(w*4) for y in range(h))
        verify(tmp, tools, fixture(w, h, rows))
    # Zero runs end before a nonzero residual, on a 48-byte boundary,
    # or in the scalar tail. The first row is a non-constant predictor.
    for mode, bpp in [(2, 3), (6, 4)]:
        for w in (15, 16, 17, 65, 129):
            line = bytearray(w*bpp)
            line[-4] = 137
            rows = b"\0" + rng.randbytes(w*bpp) + b"\4" + bytes(line) + b"\4" + bytes(w*bpp)
            verify(tmp, tools, fixture(w, 3, rows, color=mode))
    # 8-bit grayscale, truecolor, indexed, grayscale+alpha and transparency keys.
    colors = bytes([1, 2, 3, 50, 80, 130, 250, 255, 0])
    for mode, extra, line in [
        (0, chunk(b"tRNS", b"\0\x02"), bytes([1, 2, 3])),
        (2, chunk(b"tRNS", b"\0\x01\0\x02\0\x03"), colors),
        (3, chunk(b"PLTE", colors) + chunk(b"tRNS", bytes([255, 64])), bytes([1, 2, 0])),
        (4, b"", bytes([1, 255, 2, 170, 3, 34])),
    ]:
        data = b"".join(bytes([k]) + line*8 for k in range(5))
        if mode == 3:
            data = (b"\0"+line*8) * 5
        verify(tmp, tools, fixture(24, 5, data, color=mode, extra=extra))
    row = b"\0\0\0\0\xff"
    valid = fixture(1, 1, row)
    path = tmp / "input.png"
    z = zlib.compress(row)
    bad_inputs = [
        valid[:-1], valid+b"x", valid[:34]+b"x"+valid[35:], fixture(1, 1, row, color=2),
        fixture(1, 1, b"\x05abcd"), fixture(1, 1, row*2), fixture(1, 1, row[:-1]),
        fixture(1, 1, row, extra=chunk(b"ABCD", b"")), fixture(0xffffffff, 2, row),
        fixture(1, 1, b"\0\x01", color=3, extra=chunk(b"PLTE", b"abc")),
        fixture(1, 1, b"\0\0", color=3),
        fixture(1, 1, row, extra=chunk(b"tRNS", b"x")),
        fixture(1, 1, row, extra=valid[8:33]),
        valid[:33] + chunk(b"IDAT", z[:3]) + chunk(b"tEXt", b"k\0v") + chunk(b"IDAT", z[3:]) + valid[-12:],
        valid[:33] + chunk(b"IDAT", z[:-1]+bytes([z[-1]^1])) + valid[-12:],
    ]
    for bad in bad_inputs:
        path.write_bytes(bad)
        result = sp.run([blood, "decode", path], capture_output=True)
        assert result.returncode == 2 and not result.stdout, result
    a, b = tmp / "a.png", tmp / "b.png"
    a.write_bytes(valid)
    b.write_bytes(fixture(1, 1, b"\0\xff\xff\xff\xff"))
    assert sp.check_output([blood, "count", a, b]) == b"1\n"
    assert sp.check_output([blood, "count", a, a]) == b"0\n"
    for flags in [[], ["--fast"], ["--standard"]]:
        path.write_bytes(sp.check_output([blood, "diff", a, b, *flags]))
        assert sp.check_output([blood, "decode", path]) == b"\xff\0\0\xff"
    print(f"PNG: 28 inputs × MoonBit/libpng, 5 filters, split IDAT, {len(bad_inputs)} invalid inputs and pixelmatch OK")


def sample(w, h, pattern):
    rows = []
    rng = random.Random(42)
    for y in range(h):
        if pattern == "tiles":
            strip = b"".join(bytes([x*11 % 256, y//32*17 % 256, 127, 255])*32 for x in range((w+31)//32))
        elif pattern == "noise":
            strip = rng.randbytes(w*4)
        else:
            strip = bytes(c for x in range(w) for c in (x % 256, y % 256, (x+y) % 256, (x+2*y) % 256))
        rows.append(b"\0" + strip[:4*w])
    return fixture(w, h, b"".join(rows))


def bench(tmp, tools, w, h, pattern, threads, source=None):
    # Decode identical, adaptively filtered scanlines in all three implementations.
    path = tmp / "source.png"
    if source is None:
        path.write_bytes(sample(w, h, pattern))
        sp.run([tools[1], "convert", path, tmp/"src.rgba", tmp/"ref.png"], check=True)
        source = (tmp/"ref.png").read_bytes()
    sizes = verify(tmp, tools, source)
    print(f"{pattern} {w}x{h}, PNG bytes {sizes}", flush=True)
    results = {}
    for cmd in [[tools[1], "bench", path], [tools[2], "bench", path, tmp/"out.rgba", tmp/"out.png"],
                [tmp/"bench", path, tmp/"result.png"]]:
        output = sp.check_output(cmd, text=True, env=dict(os.environ, BLOOD_THREADS=str(threads)))
        for line in output.splitlines():
            if line.startswith("{"):
                row = json.loads(line)
                name, count, times = row["name"], row["stats"]["iters_per_sample"], row["batch_ns"]
            else:
                name, n, *samples = line.split()
                count, times = int(n), list(map(int, samples))
            assert len(times) == 15 and min(times) > 0
            results[name] = [t / count / 1e6 for t in times]
            print(f"{name:24} {statistics.median(results[name]):8.3f} ms", flush=True)
    assert (tmp/"result.png").read_bytes() == (tmp/"blood.png").read_bytes()
    return {"pattern": pattern, "width": w, "height": h, "png_bytes": sizes, "times_ms": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--input", type=Path, action="append", default=[], help="also measure a local PNG")
    parser.add_argument("--threads", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args()
    if not 1 <= args.threads <= 4096:
        parser.error("--threads must be in 1..4096")
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        tools = build(tmp, args.bench)
        check(tmp, tools)
        if args.bench:
            cases = [bench(tmp, tools, w, h, p, args.threads)
                     for w, h, p in [(200, 200, "tiles"), (1920, 1080, "tiles"), (1920, 1080, "gradient"), (512, 512, "noise")]]
            for file in args.input:
                data = file.read_bytes()
                w, h = struct.unpack_from(">II", data, 16)
                cases.append(bench(tmp, tools, w, h, file.name, args.threads, data))
            path = ROOT / "dist/png-bench.json"
            path.parent.mkdir(exist_ok=True)
            versions = {cmd[0]: sp.check_output(cmd, text=True).strip() for cmd in
                        [["blood", "--version"], ["moon", "version", "--all"], ["pkg-config", "--modversion", "libpng"]]}
            path.write_text(json.dumps({"threads": args.threads, "versions": versions, "cases": cases}, indent=2) + "\n")
            print(path)


if __name__ == "__main__":
    main()
