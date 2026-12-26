"""wasm_bind が書いたものをビルドし、node と TypeScript で確かめる。

    python3 tests/wasm_bind/check.py            すべて
    python3 tests/wasm_bind/check.py --keep     ビルドを飛ばして node と TypeScript だけ
    python3 tests/wasm_bind/check.py --opt z --wasm-opt     wasm-bind に渡すことばを足す

作業は dist/wasm_bind/ で行う。node、tsc、wasm-ld (rustc に付いてくる) が要る。
"""
import os, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / 'tests/wasm_bind'
WORK = ROOT / 'dist/wasm_bind'


def run(*args, **options):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **options)
    if done.returncode:
        sys.exit(f'失敗: {" ".join(map(str, args))}\n{done.stdout}{done.stderr}')
    return done.stdout


def linker():
    libdir = run('rustc', '--print', 'target-libdir').strip()
    return {**os.environ, 'BLOOD_WASM_LD': os.environ.get('BLOOD_WASM_LD', f'{libdir}/../bin/gcc-ld/wasm-ld')}


def build():
    tool = ROOT / 'dist/wasm-bind'
    run('blood', 'build', 'blood_libs.wasm_bind.main', '--release', '-o', tool, cwd=ROOT)
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    shutil.copy(HERE / 'demo.blood', WORK)
    (WORK / 'package.blood').write_text('Package { name: "demo", version: "0.1.0" }\n')
    (WORK / 'workspace.blood').write_text('Workspace { members: [".", "glue"], toolchain: "0.0.23" }\n')
    run(tool, 'demo.blood', '--out', 'glue', '--build', *[a for a in sys.argv[1:] if a != '--keep'], cwd=WORK, env=linker())
    run('blood', 'check', cwd=WORK)
    print(f'glue/demo.wasm: {(WORK / "glue/demo.wasm").stat().st_size:,} バイト、glue/demo.js: {(WORK / "glue/demo.js").stat().st_size:,} バイト')


if '--keep' not in sys.argv:
    build()
(WORK / 'package.json').write_text('{ "type": "module" }\n')
for name in ('demo.test.mjs', 'types.ts'):
    shutil.copy(HERE / name, WORK)
print(run('node', '--expose-gc', '--test', 'demo.test.mjs', cwd=WORK).split('# tests')[-1].splitlines()[0].strip(), '件の node のテストが通った')
run('tsc', '--noEmit', '--strict', '--target', 'esnext', '--module', 'nodenext', '--lib', 'esnext,dom', 'types.ts', cwd=WORK)
print('types.ts の型が合った')
