"""pkgs/ の全パッケージに wasm_bind を掛け、書いたものを確かめる。

    python3 tests/wasm_bind/packages.py            すべて
    python3 tests/wasm_bind/packages.py --used     node で動かすものだけ

1. 渡せるものだけを書き出し (--skip)、JavaScript の文法を node で見る。
2. Blood の側をまとめて `blood check` に掛ける。
3. packages.test.mjs が使うパッケージを wasm にして、node から動かす。
作業は dist/wasm-bind-packages/ で行う。先に `blood build blood_libs.wasm_bind.main --release -o dist/wasm-bind` が要る。
"""
import collections, concurrent.futures, os, pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / 'tests/wasm_bind'
WORK = ROOT / 'dist/wasm-bind-packages'
TOOL = ROOT / 'dist/wasm-bind'


def run(*args, **options):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **options)
    if done.returncode:
        sys.exit(f'失敗: {" ".join(map(str, args))}\n{done.stdout}{done.stderr}')
    return done


def bind(package):
    """接着コードを書き、書き出した数と、飛ばしたものの理由を返す。何も書けなければ None。"""
    files = [f for f in sorted(package.glob('*.blood')) if f.name != 'package.blood' and not f.name.endswith('_tests.blood')]
    if not files:
        return None
    caps = re.search(r'^    caps: \[(.*?)\]', (package / 'package.blood').read_text(), re.M)
    extra = [y for c in (caps[1].split(',') if caps else []) if c.strip() for y in ('--caps', c.strip().lstrip('.'))]
    out = WORK / 'glue' / package.name
    done = run(TOOL, *files, '--package', package.name, '--skip', '--out', out, *extra, cwd=WORK)
    script, = out.glob('*.js')
    run('node', '--check', script)
    glue, = out.glob('*_wasm.blood')
    reasons = [re.sub('`[^`]*`', '`…`', line.split('left out: ')[1]) for line in done.stderr.splitlines()]
    return glue.read_text().count('@export("bg_'), reasons


def build(name):
    out = WORK / 'glue' / name
    glue, = out.glob('*_wasm.blood')
    wasm = next(out.glob('*.js')).with_suffix('.wasm')
    libdir = run('rustc', '--print', 'target-libdir').stdout.strip()
    env = {**os.environ, 'BLOOD_WASM_LD': os.environ.get('BLOOD_WASM_LD', f'{libdir}/../bin/gcc-ld/wasm-ld')}
    run('blood', 'build', glue.stem, '--emit', 'cdylib', '--target', 'wasm32-unknown-unknown', '--release', '--opt', '3', '--lto', 'full', '-o', wasm, cwd=WORK, env=env)
    run(TOOL, '--finish', wasm)


used = re.findall(r"from '\./glue/(\w+)/", (HERE / 'packages.test.mjs').read_text())
shutil.rmtree(WORK / 'glue', ignore_errors=True)
shutil.copytree(ROOT / 'pkgs', WORK / 'pkgs', dirs_exist_ok=True)
shutil.copy(ROOT / 'package.lock', WORK)
(WORK / 'workspace.blood').write_text('Workspace { members: ["pkgs/*", "glue/*"], toolchain: "0.0.23" }\n')
(WORK / 'package.json').write_text('{ "type": "module" }\n')
packages = [p for p in sorted((ROOT / 'pkgs').iterdir()) if p.is_dir() and ('--used' not in sys.argv or p.name in used)]
with concurrent.futures.ThreadPoolExecutor() as pool:
    found = [x for x in pool.map(bind, packages) if x]
print(f'{len(found)} パッケージから {sum(n for n, _ in found):,} 個を書き出した。飛ばしたもの:')
for reason, n in collections.Counter(r for _, rs in found for r in rs).most_common():
    print(f'  {n:4} {reason}')
if '--used' not in sys.argv:
    run('blood', 'check', cwd=WORK)
    print('Blood の側が型検査を通った')
for name in used:
    build(name)
shutil.copy(HERE / 'packages.test.mjs', WORK)
print(run('node', '--test', 'packages.test.mjs', cwd=WORK).stdout.split('# tests')[-1].splitlines()[0].strip(), f'件の node のテストが通った ({", ".join(used)})')
