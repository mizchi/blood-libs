"""Blood の .wasm の大きさを、標準ライブラリを書き換える前と後で比べる。

    python3 bench/wasm_size/run.py [--blood-repo ../blood]            大きさ、答え、速さ
    python3 bench/wasm_size/run.py [--blood-repo ../blood] --rust     Rust で書いた同じ見本も
    python3 bench/wasm_size/run.py [--blood-repo ../blood] --tests    書き換えた標準ライブラリのテスト

--blood-repo は Blood 本体のリポジトリ。0.0.23 の std/ を取り出して使う。作業は dist/wasm-size/ で行う。
wasm-opt (Binaryen) と Node.js が要る。--rust には wasm32-unknown-unknown と wasm32-wasip1 も要る。
"""
import argparse, concurrent.futures, gzip, os, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / 'bench/wasm_size'
WORK = ROOT / 'dist/wasm-size'
RELEASE = 'f3fc22cb'  # v0.0.23
CDYLIB = ['--emit', 'cdylib', '--target', 'wasm32-unknown-unknown']
WASI = ['--target', 'wasm32-wasip1']
FEATURES = ['simd', 'bulk-memory', 'nontrapping-float-to-int', 'sign-ext', 'mutable-globals', 'multivalue', 'reference-types']
SAMPLES = {
    'add': '''@export("w_add") pub fn w_add(a: u32, b: u32) -> u32 { a + b }
pub fn root() -> u64 { 0 }''',
    'bytes': '''@export("w_sum") pub fn w_sum(s: [u8]) -> u32 {
    let h: u32 = 0
    for b in s { h = h.wrapping_mul(31).wrapping_add(b.to_u32()) }
    h
}''',
    'upper': '''@export("w_upper") pub fn w_upper(s: [u8]) -> u32 {
    let out: Vec<u8> = []
    for b in s { out.push(if b >= 97 && b <= 122 { b - 32 } else { b }) }
    let h: u32 = 0
    for b in out { h = h.wrapping_mul(31).wrapping_add(b.to_u32()) }
    h
}''',
    'fmt': '''@export("w_fmt") pub fn w_fmt(a: u32, b: i64) -> u32 {
    let s = "a=$a b=$b"
    s.len.to_u32()
}''',
    'map': '''@export("w_words") pub fn w_words(s: [u8]) -> u32 {
    let text = s.to_str() ?? ""
    let seen = Map.new<str, u32>()
    for w in std.text.split(text, " ") { seen.insert(w.clone(), (seen.get(w) ?? 0) + 1) }
    let most: u32 = 0
    for n in seen.values() { most = std.num.max(most, n) }
    most
}''',
    'json': '''@derive(std.Json)
pub struct Item { id: u32, name: str, tags: Vec<str> }
@export("w_json") pub fn w_json(s: [u8]) -> u32 {
    match (try std.json.decode_bytes<Item>(s)) {
        .Ok(x) => std.json.encode(x).len.to_u32()
        .Err(_) => 0
    }
}''',
    'hello': '''pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } { std.sys.Stdio.write_out("hello\\n")? }''',
    'cat': '''pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {
    let text = std.sys.Stdio.read_all_bytes(1 << 30)?
    let n: u32 = 0
    for b in text.view_of() { if b == 10 { n += 1 } }
    std.sys.Stdio.write_out("$n lines\\n")?
}''',
}
PROGRAMS = ('hello', 'cat')
TESTS = '''bytes bytes/ops num rt/str rt/buf rt/buf_realloc slice slice_array_eq text text/fmt text/ops text/split
           map json json_f32 json_derive json_derive_orphan'''.split()


def run(*args, **options):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **options)
    if done.returncode:
        sys.exit(f'失敗: {" ".join(map(str, args))}\n{done.stdout}{done.stderr}')
    return done.stdout


def workspace(folder, repo, patch):
    """自分の std/ を持つワークスペースを作る。std が最初の仲間だと、配布物の代わりにそれが使われる。"""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    archive = subprocess.run(['git', '-C', repo, 'archive', RELEASE, 'std'], capture_output=True, check=True)
    subprocess.run(['tar', '-x', '-C', folder], input=archive.stdout, check=True)
    if patch:
        # dist/ は .gitignore にあるので、git apply はリポジトリの外と見なさせる
        run('git', 'apply', HERE / 'std.patch', cwd=folder, env={**os.environ, 'GIT_CEILING_DIRECTORIES': str(folder.parent)})
    (folder / 'workspace.blood').write_text('Workspace { members: ["std", "lab"] }\n')
    for name, source in SAMPLES.items():
        (folder / 'lab' / name).mkdir(parents=True)
        (folder / 'lab' / name / f'{name}.blood').write_text(f'namespace lab.{name}\n{source}\n')
    (folder / 'lab/package.blood').write_text('Package { name: "lab", version: "0.1.0", entry: "lab.hello.main", ffi: Ffi { symbols: ["w_*"] } }\n')


def sizes(wasm):
    """そのまま、wasm-opt の後、さらに gzip した後の大きさ。"""
    small = wasm.with_suffix('.opt.wasm')
    run('wasm-opt', '-Oz', '--converge', *[f'--enable-{f}' for f in FEATURES], wasm, '-o', small)
    return wasm.stat().st_size, small.stat().st_size, len(gzip.compress(small.read_bytes(), 9))


def build(folder, name):
    wasm = folder / f'{name}.wasm'
    entry = [f'lab.{name}.main', *WASI] if name in PROGRAMS else [f'lab.{name}', *CDYLIB]
    # 同時に走らせるので、置き場は見本ごとに分ける
    run('blood', '--db', WORK / f'db/{folder.name}-{name}', 'build', *entry, '--release', '--opt', 'z', '--lto', 'full', '-o', wasm,
        cwd=folder, env={**os.environ, 'BLOOD_JOBS': '1'})
    return sizes(wasm)


def build_rust(name):
    target = 'wasm32-wasip1' if name in PROGRAMS else 'wasm32-unknown-unknown'
    what = ['--bin', name] if name in PROGRAMS else ['--lib', '--features', name]
    out = WORK / f'rust/{name}'
    run('cargo', 'build', '--release', '--target', target, *what, cwd=HERE, env={**os.environ, 'CARGO_TARGET_DIR': str(out)})
    return sizes(out / target / 'release' / (f'{name}.wasm' if name in PROGRAMS else 'wasm_size.wasm'))


options = argparse.ArgumentParser()
options.add_argument('--blood-repo', type=pathlib.Path, default=ROOT.parent / 'blood')
options.add_argument('--rust', action='store_true')
options.add_argument('--tests', action='store_true')
options = options.parse_args()
WORK.mkdir(parents=True, exist_ok=True)
before, after = WORK / 'before', WORK / 'after'
workspace(after, options.blood_repo.resolve(), True)
if options.tests:
    print(run('blood', '--db', WORK / 'db/tests', 'test', *[f'std/{t}_tests.blood' for t in TESTS], cwd=after).splitlines()[-1])
    sys.exit()
workspace(before, options.blood_repo.resolve(), False)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    columns = {folder.name: pool.map(lambda name, folder=folder: build(folder, name), SAMPLES) for folder in (before, after)}
    columns = {label: list(rows) for label, rows in columns.items()}
if options.rust:
    columns['rust'] = [build_rust(name) for name in SAMPLES]
print('見本   ' + ''.join(f'{label + ":  .wasm  wasm-opt    gzip":>36}' for label in columns))
for name, *rows in [*zip(SAMPLES, *columns.values()), ('計', *[tuple(map(sum, zip(*rows))) for rows in columns.values()])]:
    print(f'{name:7}' + ''.join(f'{a:>18,}{b:>10,}{c:>8,}' for a, b, c in rows))
print(run('node', '--no-warnings', HERE / 'check.mjs', before, after), end='')
