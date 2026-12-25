"""wasm_bind と wasm-bindgen の橋渡しの速さを、同じ関数で比べる。

    python3 bench/wasm_bind/run.py [--opt z|3]

作業は dist/wasm-bind-bench/ で行う。rustup の wasm32-unknown-unknown と、wasm-bindgen-cli 0.2.131 が要る
(WASM_BINDGEN で場所を指せる)。
"""
import json, os, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / 'bench/wasm_bind'
WORK = ROOT / 'dist/wasm-bind-bench'
level = sys.argv[sys.argv.index('--opt') + 1] if '--opt' in sys.argv else 'z'


def run(*args, **options):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **options)
    if done.returncode:
        sys.exit(f'失敗: {" ".join(map(str, args))}\n{done.stdout}{done.stderr}')
    return done.stdout


WORK.mkdir(parents=True, exist_ok=True)
linker = run('rustc', '--print', 'target-libdir').strip() + '/../bin/gcc-ld/wasm-ld'
env = {**os.environ, 'BLOOD_WASM_LD': os.environ.get('BLOOD_WASM_LD', linker), 'CARGO_TARGET_DIR': str(WORK / 'target')}
run('blood', 'build', 'blood_libs.wasm_bind.main', '--release', '-o', ROOT / 'dist/wasm-bind', cwd=ROOT)
shutil.copy(HERE / 'side.blood', WORK)
(WORK / 'package.blood').write_text('Package { name: "side", version: "0.1.0" }\n')
(WORK / 'workspace.blood').write_text('Workspace { members: [".", "blood"], toolchain: "0.0.23" }\n')
run(ROOT / 'dist/wasm-bind', 'side.blood', '--out', 'blood', '--build', '--opt', level, cwd=WORK, env=env)
run('cargo', 'build', '--release', '--target', 'wasm32-unknown-unknown', '--manifest-path', HERE / 'Cargo.toml',
    env={**env, 'CARGO_PROFILE_RELEASE_OPT_LEVEL': level})
run(os.environ.get('WASM_BINDGEN', 'wasm-bindgen'), '--target', 'web', '--out-dir', WORK / 'rust', '--no-typescript',
    WORK / 'target/wasm32-unknown-unknown/release/side.wasm')
(WORK / 'package.json').write_text('{ "type": "module" }\n')
shutil.copy(HERE / 'bench.mjs', WORK)
report = json.loads(run('node', 'bench.mjs', cwd=WORK))
(blood_wasm, blood_js), (rust_wasm, rust_js) = report['size']['blood'], report['size']['rust']
print(f'| What crosses | wasm_bind | wasm-bindgen | Speed (wasm-bindgen = 1) |\n| --- | ---: | ---: | ---: |')
for name, (blood, rust) in report['scenes'].items():
    print(f'| {name} | {blood:,.0f} ns | {rust:,.0f} ns | {rust / blood:.2f} |')
print(f'\n.wasm: {blood_wasm:,} / {rust_wasm:,} バイト、.js: {blood_js:,} / {rust_js:,} バイト')
