"""wasm_bind と wasm-bindgen の橋渡しを、同じ関数で比べる。

    python3 bench/wasm_bind/run.py [--opt z|3]     速さ
    python3 bench/wasm_bind/run.py --sizes         .wasm の大きさ (--opt z)

作業は dist/wasm-bind-bench/ で行う。rustup の wasm32-unknown-unknown と、wasm-bindgen-cli 0.2.131 が要る
(WASM_BINDGEN で場所を指せる)。--sizes には wasm-opt (Binaryen) も要る。
"""
import json, os, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / 'bench/wasm_bind'
WORK = ROOT / 'dist/wasm-bind-bench'
TOOL = ROOT / 'dist/wasm-bind'
level = sys.argv[sys.argv.index('--opt') + 1] if '--opt' in sys.argv else 'z'
# 1 つのことしかしないモジュール: Blood と Rust。
SMALL = {
    'numbers': ('@overflow(wrap)\npub fn add(a: u32, b: u32) -> u32 { a + b }',
                '#[wasm_bindgen] pub fn add(a: u32, b: u32) -> u32 { a.wrapping_add(b) }'),
    'text': ('pub fn greet(name: str) -> str { "Hello, $name!" }',
             '#[wasm_bindgen] pub fn greet(name: &str) -> String { format!("Hello, {name}!") }'),
    'object': ('''@derive(Copy)
pub struct Counter { priv n: u32 }
pub fn Counter.new(n: u32) -> Counter { Counter { n } }
@overflow(wrap)
pub fn Counter.add(mut c: Counter, by: u32) -> u32 {
    c.n += by
    c.n
}''', '''#[wasm_bindgen] pub struct Counter { n: u32 }
#[wasm_bindgen] impl Counter {
    #[wasm_bindgen(constructor)] pub fn new(n: u32) -> Counter { Counter { n } }
    pub fn add(&mut self, by: u32) -> u32 { self.n = self.n.wrapping_add(by); self.n }
}'''),
}


def run(*args, **options):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **options)
    if done.returncode:
        sys.exit(f'失敗: {" ".join(map(str, args))}\n{done.stdout}{done.stderr}')
    return done.stdout


WORK.mkdir(parents=True, exist_ok=True)
linker = run('rustc', '--print', 'target-libdir').strip() + '/../bin/gcc-ld/wasm-ld'
env = {**os.environ, 'BLOOD_WASM_LD': os.environ.get('BLOOD_WASM_LD', linker), 'CARGO_TARGET_DIR': str(WORK / 'target')}
run('blood', 'build', 'blood_libs.wasm_bind.main', '--release', '-o', TOOL, cwd=ROOT)


def build_blood(source, folder, name='side'):
    """folder/blood/ に書き、.wasm の場所を返す。"""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f'{name}.blood').write_text(source)
    (folder / 'package.blood').write_text(f'Package {{ name: "{name}", version: "0.1.0" }}\n')
    (folder / 'workspace.blood').write_text('Workspace { members: [".", "blood"], toolchain: "0.0.23" }\n')
    run(TOOL, f'{name}.blood', '--out', 'blood', '--build', '--opt', level, cwd=folder, env=env)
    return folder / f'blood/{name}.wasm'


def build_rust(manifest, folder, name='side'):
    run('cargo', 'build', '--release', '--target', 'wasm32-unknown-unknown', '--manifest-path', manifest,
        env={**env, 'CARGO_PROFILE_RELEASE_OPT_LEVEL': level})
    # 関数の名前は、Blood の側には初めから無い。
    run(os.environ.get('WASM_BINDGEN', 'wasm-bindgen'), '--target', 'web', '--out-dir', folder / 'rust', '--no-typescript',
        '--remove-name-section', '--remove-producers-section', WORK / f'target/wasm32-unknown-unknown/release/{name}.wasm')
    return folder / f'rust/{name}_bg.wasm'


modules = {'side': (build_blood((HERE / 'side.blood').read_text(), WORK), build_rust(HERE / 'Cargo.toml', WORK))}

if '--sizes' in sys.argv:
    for name, (blood, rust) in SMALL.items():
        folder = WORK / 'small' / name
        (folder / 'src').mkdir(parents=True, exist_ok=True)
        (folder / 'src/lib.rs').write_text(f'use wasm_bindgen::prelude::*;\n{rust}\n')
        (folder / 'Cargo.toml').write_text((HERE / 'Cargo.toml').read_text().replace('name = "side"', f'name = "{name}"'))
        shutil.copy(HERE / 'Cargo.lock', folder)
        modules[name] = build_blood(f'namespace {name}\n{blood}\n', folder, name), build_rust(folder / 'Cargo.toml', folder, name)
    print('| Module | wasm_bind | wasm-bindgen | wasm_bind, wasm-opt | wasm-bindgen, wasm-opt |\n| --- | ---: | ---: | ---: | ---: |')
    for name, (blood, rust) in modules.items():
        small = [WORK / 'small.blood.wasm', WORK / 'small.rust.wasm']
        for source, to in zip((blood, rust), small):
            shutil.copy(source, to)
        run(TOOL, '--finish', small[0], '--opt', level, '--wasm-opt')
        run('wasm-opt', small[1], f'-O{level}', '-o', small[1])
        print(f'| {name} |', ' | '.join(f'{f.stat().st_size:,}' for f in (blood, rust, *small)), '|')
    sys.exit()

(WORK / 'package.json').write_text('{ "type": "module" }\n')
shutil.copy(HERE / 'bench.mjs', WORK)
report = json.loads(run('node', 'bench.mjs', cwd=WORK))
(blood_wasm, blood_js), (rust_wasm, rust_js) = report['size']['blood'], report['size']['rust']
print('| What crosses | wasm_bind | wasm-bindgen | Speed (wasm-bindgen = 1) |\n| --- | ---: | ---: | ---: |')
for name, (blood, rust) in report['scenes'].items():
    print(f'| {name} | {blood:,.0f} ns | {rust:,.0f} ns | {rust / blood:.2f} |')
print(f'\n.wasm: {blood_wasm:,} / {rust_wasm:,} バイト、.js: {blood_js:,} / {rust_js:,} バイト')
