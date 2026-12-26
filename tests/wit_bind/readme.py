#!/usr/bin/env python3
"""pkgs/wit_bind/README.md の例を、書いてあるとおりに作って動かす。

使い方: readme.py dist/wit-bind WORK [WASI]
WASI は、WASI 0.3 の WIT (cli・clocks・http など) が入ったフォルダー。あれば HTTP の例も作る。
JavaScript の例には jco と node が、HTTP の例を動かすには `serve` のできる wasmtime 51 以上が PATH に要る。無いものは飛ばして、そう書く。
"""
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
tool, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
wasi = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
blocks = re.findall(r'^```(\w+)\n(.*?)^```$', (ROOT / 'pkgs/wit_bind/README.md').read_text(), re.M | re.S)


def block(language, mark):
    found = [text for l, text in blocks if l == language and mark in text]
    assert len(found) == 1, f'README の {language} の例で「{mark}」があるものが {len(found)} 個ある'
    return found[0]


def run(*words, cwd):
    r = subprocess.run([str(w) for w in words], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'失敗: {" ".join(map(str, words))}\n{r.stdout[-3000:]}{r.stderr[-3000:]}')
    return r.stdout


def project(name, files, *options):
    """`files` を置き、名前が `name` の world を部品にする。ワークスペースのフォルダーは、Blood のキャッシュが増えないように残す。"""
    at = work / name
    at.mkdir(parents=True, exist_ok=True)
    for old in at.iterdir():
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    files |= {
        f'{name}/package.blood': f'Package {{ name: "{name}", version: "0.1.0", deps: [Dep {{ name: "{name}_wit" }}] }}\n',
        'workspace.blood': f'Workspace {{ members: ["{name}", "{name}_wit", "{name}_glue"], toolchain: "0.0.23" }}\n',
    }
    for path, text in files.items():
        (at / path).parent.mkdir(parents=True, exist_ok=True)
        (at / path).write_text(text)
    if (at / 'wit/deps').is_dir():
        for f in wasi.glob('*.wit'):
            shutil.copy(f, at / 'wit/deps')
    run(tool, 'wit', '--out', '.', *options, cwd=at)
    run('blood', 'check', cwd=at)
    print(f'{name}: check ok', flush=True)
    return at


def build(at, *options):
    run(tool, 'wit', '--out', '.', '--build', '--opt', 'z', *options, cwd=at)
    print(f'{at.name}: {(at / f"{at.name}.wasm").stat().st_size:,} bytes', flush=True)


# 店の例: 作って、テストして、JavaScript から呼ぶ。
notes = project('notes', {
    'wit/notes.wit': block('wit', 'package my:notes;'),
    'notes/notes.blood': block('blood', 'pub fn Shelf.put'),
    'notes/notes_tests.blood': block('blood', 'layer Silent'),
})
names = lambda text: set(re.findall(r'^pub (?:fn|struct) ([\w.#]+)', text, re.M))
assert names(run(tool, 'wit', '--stubs', cwd=notes)) == names(block('blood', 'pub fn Shelf.put')), '--stubs が出す関数と違う'
assert 'passed=1 failed=0' in run('blood', 'test', cwd=notes)
print('notes: test ok')
build(notes)
if shutil.which('jco') and shutil.which('node'):
    run('jco', 'transpile', 'notes.wasm', '-o', 'web', '--map', 'my:notes/log=../log.js', cwd=notes)
    (notes / 'log.js').write_text('export const write = text => console.log(text)\n')
    (notes / 'package.json').write_text('{"type": "module"}')
    script = block('js', 'new store.Shelf').replace("shelf.find('a') ", "console.log(shelf.find('a')) ")
    (notes / 'run.js').write_text(script)
    out = run('node', 'run.js', cwd=notes)
    assert out == "a note: a\n{ title: 'a', text: 'one' }\n{ tag: 'missing', val: 'b' }\n", out
    print('notes: JavaScript ok')
else:
    print('notes: jco か node が無いので、JavaScript の例は飛ばした')

# 2 つを同時に始める例。
body = ''.join(f'    {line}\n' for line in block('blood', 'start_load').splitlines())
project('app', {
    'wit/app.wit': 'package my:app;\nworld app {\n  import files: interface { load: async func(name: string) -> string; }\n  export run: async func() -> string;\n}\n',
    'app/app.blood': f'namespace app\n\npub fn run() -> str needs {{ app_wit.Files, app_wit.Async }} {{\n{body}    "$body $first ${{texts.0}} ${{texts.1}}"\n}}\n',
})

# HTTP の例: 作って、呼ぶ。
if not wasi:
    print('app: WASI の WIT が渡されていないので、HTTP の例は飛ばした')
    sys.exit()
app = project('app', {
    'wit/app.wit': block('wit', 'package my:shout;'),
    'wit/deps/.keep': '',
    'app/app.blood': block('blood', 'namespace app.http.handler'),
}, '--reply', 'handle')
build(app, '--reply', 'handle')
command = next(line for line in block('sh', 'wasmtime serve').splitlines() if line.startswith('wasmtime')).split()
if not shutil.which('wasmtime') or subprocess.run(['wasmtime', 'serve', '--help'], capture_output=True).returncode:
    print('app: wasmtime serve が無いので、HTTP の例は動かしていない')
    sys.exit()
server = subprocess.Popen(command[:-1] + ['--addr', '127.0.0.1:8099', command[-1]], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    ask = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for left in range(50, -1, -1):
        try:
            got = ask.open('http://127.0.0.1:8099/', b'hello', timeout=10).read()
            break
        except OSError:
            if not left:
                raise
            time.sleep(0.1)
    assert got == b'HELLO', got
    print('app: HTTP ok')
finally:
    server.terminate()
    server.wait()
