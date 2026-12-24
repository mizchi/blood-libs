"""Run from the package root with 'just flat-test'."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(*args, status=0):
    proc = subprocess.run(args, capture_output=True)
    if proc.returncode != status:
        raise RuntimeError(f"{args} exited {proc.returncode}: {proc.stderr.decode()}")
    return proc.stdout


def check_rejected_fields(directory):
    package = directory / "negative"
    package.mkdir()
    (package / "package.blood").write_text('Package { name: "playground" }\n')
    for source in ["flat_derive.blood", "flat_schema.blood", "flat_writer.blood", "flatbuffers.blood"]:
        shutil.copy(source, package)
    (package / "invalid.blood").write_text("""
namespace playground
@derive(playground.flatbuffers.FlatBuffers)
struct Unsupported { enabled: bool }
@derive(playground.flatbuffers.FlatBuffers)
struct UnsupportedVector { words: Vec<str> }
@derive(playground.flatbuffers.FlatBuffers)
@playground.flatbuffers.FlatBuffers(identifier: "BAD")
struct WrongId { name: str }
@derive(playground.flatbuffers.FlatBuffers)
@playground.flatbuffers.FlatBuffers(identifier: "")
struct EmptyId { name: str }
@derive(playground.flatbuffers.FlatBuffers)
struct Misplaced { @playground.flatbuffers.FlatBuffers(extension: "txt") label: str }
""")
    checked = subprocess.run(["blood", "check", "--all-errors", "--json"], cwd=package, capture_output=True)
    errors = json.loads(checked.stdout)["diagnostics"]
    expected = {"enabled": 1, "words": 1, "identifier": 2, "label": 1}
    assert checked.returncode != 0 and len(errors) == sum(expected.values()), errors
    for field, count in expected.items():
        assert sum(f"rejected derive_attr: {field}:" in error for error in errors) == count, errors
    print("Unsupported fields and wrong identifier rejected at compile time")


def check_schema(directory, cli):
    generated = run(cli, "schema")
    saved = Path("examples/snapshot.fbs")
    if not saved.is_file() or saved.read_bytes() != generated:
        raise SystemExit("examples/snapshot.fbs が古いか見つかりません。just flat-schema で再生成してください")
    schema = directory / saved.name
    schema.write_bytes(generated)
    print(f"Generated schema matches {saved} ({len(generated)} B)")
    return schema


def check_interop(directory, cli, flatc, schema, sample):
    source = directory / "source.json"
    source.write_text(json.dumps(sample, ensure_ascii=False), encoding="utf-8")
    expected = {"revision": 0, **sample}

    # flatc -> Blood. Default scalars can be absent from the vtable.
    run(flatc, "-b", "--strict-json", "-o", directory, schema, source)
    official = source.with_suffix(".bkvs")
    assert json.loads(run(cli, "decode", official)) == expected
    assert run(cli, "get", official, "missing", status=1) == b""
    for entry in sample["entries"]:
        assert run(cli, "get", official, entry["key"]) == entry["value"].encode() + b"\n"
    keys = [entry["key"] for entry in sample["entries"]]
    if keys != sorted(keys):
        assert run(cli, "get-sorted", official, keys[0], status=2) == b""
    else:
        assert run(cli, "get-sorted", official, "missing", status=1) == b""
        if keys:
            assert run(cli, "get-sorted", official, *keys) == b"".join(
                row["value"].encode() + b"\n" for row in sample["entries"]
            )

    # Blood -> flatc. Compare values since table layout and padding can vary.
    encoded = directory / "blood.bkvs"
    encoded.write_bytes(run(cli, "encode", source))
    run(flatc, "-t", "--strict-json", "--defaults-json", "-o", directory, schema, "--", encoded)
    assert json.loads(encoded.with_suffix(".json").read_bytes()) == expected
    print(f"{len(sample['entries'])} entries, Blood {encoded.stat().st_size} B, flatc {official.stat().st_size} B")

    encoded.write_bytes(b"\x00" * 4 + b"BAD!")
    assert run(cli, "decode", encoded, status=2) == b""


def check_export(directory, cli):
    kv = directory / "kv"
    run("blood", "build", "playground.kv.main", "-o", kv)
    wal = directory / "source.wal"
    run(kv, "--db", wal, "put", "z", "old")
    run(kv, "--db", wal, "put", "z", "new")
    run(kv, "--db", wal, "put", "tmp", "-")
    run(kv, "--db", wal, "delete", "tmp")
    run(kv, "--db", wal, "put", "a", "日本語")
    # Recovery may truncate this incomplete record on the in-memory copy only.
    original = wal.read_bytes() + b"!BK"
    wal.write_bytes(original)
    exported = directory / "export.bkvs"
    exported.write_bytes(run(cli, "export", wal))
    assert wal.read_bytes() == original
    assert run(cli, "get-sorted", exported, "z", "a", "z") == "new\n日本語\nnew\n".encode()
    assert json.loads(run(cli, "decode", exported)) == {
        "revision": 0,
        "entries": [{"key": "a", "value": "日本語"}, {"key": "z", "value": "new"}],
    }
    print("WAL export OK")


if __name__ == "__main__":
    compiler = os.environ.get("FLATC") or shutil.which("flatc") or ".blood/tools/flatc"
    if not shutil.which(compiler):
        raise SystemExit("flatc が必要です。PATH か FLATC に指定してください")
    print(run(compiler, "--version").decode().strip())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        check_rejected_fields(root)
        snapshot = root / "snapshot"
        run("blood", "build", "playground.snapshot.main", "-o", snapshot)
        schema = check_schema(root, snapshot)
        check_interop(root, snapshot, compiler, schema, json.loads(Path("examples/snapshot.json").read_bytes()))
        check_interop(root, snapshot, compiler, schema, {"entries": []})
        check_interop(root, snapshot, compiler, schema, {"entries": [{"key": "", "value": "a\x00b"}]})
        check_interop(root, snapshot, compiler, schema, {"entries": [
            {"key": key, "value": str(i)} for i, key in enumerate(["", "a", "ab", "日本", "🩸"])
        ]})
        check_export(root, snapshot)
