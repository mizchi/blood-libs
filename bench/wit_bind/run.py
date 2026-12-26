"""wit_bind と wit-bindgen を、同じ WIT の部品どうしで比べる。

    python3 bench/wit_bind/run.py [--opt 3|z]     速さ (既定は 3)
    python3 bench/wit_bind/run.py --sizes         部品の大きさ (--opt z)

作業は dist/wit-bind-bench/ で行う。rustup の wasm32-unknown-unknown、wasm-tools、wasmtime 51 以上が要る。
呼ぶ側と呼ばれる側をそれぞれ Rust と Blood で作り、組み合わせて、呼ぶ側の中で時間を測る。
"""
import os, pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / 'bench/wit_bind'
WORK = ROOT / 'dist/wit-bind-bench'
TOOL = ROOT / 'dist/wit-bind'
level = sys.argv[sys.argv.index('--opt') + 1] if '--opt' in sys.argv else 'z' if '--sizes' in sys.argv else '3'
FEATURES = ['-W', 'component-model-async']
# 1 つのことしかしない部品: Blood と Rust。
SMALL = {
    'numbers': ('namespace side\n@overflow(wrap)\npub fn add(a: u32, b: u32) -> u32 { a + b }',
                'impl Guest for Component { fn add(a: u32, b: u32) -> u32 { a.wrapping_add(b) } }'),
    'text': ('namespace side\npub fn greet(name: str) -> str { "Hello, $name!" }',
             'impl Guest for Component { fn greet(name: String) -> String { format!("Hello, {name}!") } }'),
    'object': ('''namespace side.counters
pub struct Counter { priv n: u32 }
pub fn Counter.new(n: u32) -> side.counters.Counter { side.counters.Counter { n } }
pub fn Counter.drop(move this: side.counters.Counter) {}
@overflow(wrap)
pub fn Counter.add(mut this: side.counters.Counter, by: u32) -> u32 {
    this.n += by
    this.n
}''', '''use std::cell::Cell;
struct Counter(Cell<u32>);
impl exports::counters::Guest for Component { type Counter = Counter; }
impl exports::counters::GuestCounter for Counter {
    fn new(n: u32) -> Self { Counter(Cell::new(n)) }
    fn add(&self, by: u32) -> u32 { self.0.set(self.0.get().wrapping_add(by)); self.0.get() }
}'''),
    'later': ('namespace side\npub fn later(x: u32) -> u32 { x }',
              'impl Guest for Component { async fn later(x: u32) -> u32 { x } }'),
}


def run(*args, **options):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **options)
    if done.returncode:
        sys.exit(f'失敗: {" ".join(map(str, args))}\n{done.stdout}{done.stderr}')
    return done.stdout


WORK.mkdir(parents=True, exist_ok=True)
linker = run('rustc', '--print', 'target-libdir').strip() + '/../bin/gcc-ld/wasm-ld'
env = {**os.environ, 'BLOOD_WASM_LD': os.environ.get('BLOOD_WASM_LD', linker), 'CARGO_TARGET_DIR': str(WORK / 'target')}
run('blood', 'build', 'blood_libs.wit_bind.main', '--release', '-o', TOOL, cwd=ROOT)


def build_blood(world, name, source):
    """部品の場所を返す。"""
    folder = WORK / f'blood-{world}'
    (folder / name).mkdir(parents=True, exist_ok=True)
    (folder / name / f'{name}.blood').write_text(source)
    (folder / name / 'package.blood').write_text(f'Package {{ name: "{name}", version: "0.1.0", deps: [Dep {{ name: "{name}_wit" }}] }}\n')
    (folder / 'workspace.blood').write_text(f'Workspace {{ members: ["{name}", "{name}_wit", "{name}_glue"], toolchain: "0.0.23" }}\n')
    run(TOOL, HERE / 'calls.wit', '--world', world, '--package', name, '--name', name, '--out', '.', '--build', '--opt', level, cwd=folder, env=env)
    return folder / f'{name}.wasm'


def build_rust(world, folder, *options):
    run('cargo', 'build', '--release', '--target', 'wasm32-unknown-unknown', *options, cwd=folder, env={**env, 'CARGO_PROFILE_RELEASE_OPT_LEVEL': level})
    out = WORK / f'rust-{world}.wasm'
    run('wasm-tools', 'component', 'new', WORK / 'target/wasm32-unknown-unknown/release/calls.wasm', '-o', out)
    return out


def sizes():
    print('| What the component has | `wit_bind` | `wit-bindgen` |\n| --- | ---: | ---: |')
    names = {'numbers': 'One function of numbers', 'text': 'One function of text', 'object': 'One resource with a method', 'later': 'One async function'}
    for world, (blood, rust) in SMALL.items():
        a = build_blood(world, 'side', blood).stat().st_size
        folder = WORK / f'small-{world}'
        (folder / 'src').mkdir(parents=True, exist_ok=True)
        shutil.copy(HERE / 'Cargo.toml', folder)
        shutil.copy(HERE / 'calls.wit', folder)
        (folder / 'src/lib.rs').write_text(f'wit_bindgen::generate!({{ path: "calls.wit", world: "bench:calls/{world}" }});\nstruct Component;\nexport!(Component);\n{rust}\n')
        print(f'| {names[world]} | {a:,} | {build_rust(world, folder).stat().st_size:,} |')
    a = build_blood('side', 'side', (HERE / 'side.blood').read_text()).stat().st_size
    print(f'| All that the table of speeds calls | {a:,} | {build_rust("side", HERE, "--features", "side").stat().st_size:,} |')


def speeds():
    sides = {'Blood': build_blood('side', 'side', (HERE / 'side.blood').read_text()), 'Rust': build_rust('side', HERE, '--features', 'side')}
    runners = {'Blood': build_blood('runner', 'runner', (HERE / 'runner.blood').read_text()), 'Rust': build_rust('runner', HERE, '--features', 'runner')}
    times = {}
    for a, runner in runners.items():
        for b, side in sides.items():
            both = WORK / f'{a}-{b}.wasm'
            run('wasm-tools', 'compose', runner, '-d', side, '-o', both, '--skip-validation')
            for _ in range(3):
                text = run('wasmtime', 'run', *FEATURES, '--invoke', 'run()', both)
                for name, ps in re.findall(r'\("([^"]*)", (\d+)\)', text):
                    row = times.setdefault(name, {})
                    row[a, b] = min(row.get((a, b), 1 << 60), int(ps))
    order = [('Rust', 'Rust'), ('Rust', 'Blood'), ('Blood', 'Rust'), ('Blood', 'Blood')]
    print('| What crosses | ' + ' | '.join(f'{a} calls {b}' for a, b in order) + ' |\n| --- | ' + ' | '.join(['---:'] * 4) + ' |')
    for name, row in times.items():
        print(f'| {name} | ' + ' | '.join(f'{row[k] / 1000:,.0f} ns' for k in order) + ' |')


sizes() if '--sizes' in sys.argv else speeds()
