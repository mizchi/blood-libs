"""公式の WIT の全 world から接着コードを作り、`blood check` に通す。

使い方: codegen.py dist/wit-bind WORK PATH...
PATH は WIT のファイルかフォルダー。WORK には、作ったパッケージをメンバーに持つワークスペースができる。
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys

tool, work, *paths = sys.argv[1:]
tool = os.path.abspath(tool)
paths = [q for p in paths for q in ([f'{p}/{d}' for d in sorted(os.listdir(p)) if d.startswith('wit')] if os.path.isdir(p) and not any(f.endswith('.wit') for f in os.listdir(p)) else [p])]


def worlds(path):
    r = subprocess.run([tool, path, '--stubs', '--all-features'], capture_output=True, text=True)
    m = re.search(r'several worlds: (.*)', r.stderr)
    if m:
        return m.group(1).split(', ')
    return [] if 'has no world' in r.stderr else ['']


def one(job):
    n, path, world = job
    name = f't{n:03}'
    options = [path, '--name', name, '--package', f'{name}_user', '--all-features'] + (['--world', world] if world else [])
    r = subprocess.run([tool, *options, '--out', work], capture_output=True, text=True)
    if r.returncode:
        return name, path, world, r.stderr.strip()
    stubs = subprocess.run([tool, *options, '--stubs'], capture_output=True, text=True).stdout
    os.makedirs(f'{work}/{name}_user', exist_ok=True)
    open(f'{work}/{name}_user/{name}_user.blood', 'w').write(stubs)
    open(f'{work}/{name}_user/package.blood', 'w').write(f'Package {{ name: "{name}_user", version: "0.1.0", deps: [Dep {{ name: "{name}_wit" }}] }}\n')
    return name, path, world, ''


# Blood のビルドキャッシュはフォルダーごとに作られ、作り直すと別物になるので、中身だけを消す。
os.makedirs(work, exist_ok=True)
for old in os.scandir(work):
    if old.name != 'build':
        shutil.rmtree(old) if old.is_dir() else os.unlink(old)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    found = list(pool.map(worlds, paths))
    jobs = [(p, w) for p, ws in zip(paths, found) for w in ws]
    done = list(pool.map(one, [(i, p, w) for i, (p, w) in enumerate(jobs)]))
made = [d for d in done if not d[3]]
refused = [d for d in done if d[3]]
members = [f'"{name}_{kind}"' for name, *_ in made for kind in ('wit', 'user', 'glue')]
open(f'{work}/workspace.blood', 'w').write(f'Workspace {{ members: [{", ".join(members)}], toolchain: "0.0.23" }}\n')
open(f'{work}/index.txt', 'w').write(''.join(f'{d[0]} {d[1]} {d[2]}\n' for d in done))
for name, path, world, why in refused:
    print(f'refused: {os.path.basename(path)} {world}: {why[:300]}')
r = subprocess.run(['blood', 'check'], cwd=work, capture_output=True, text=True)
out = r.stdout + r.stderr
print(f'{len(jobs)} worlds, {len(refused)} refused, check: {"ok" if "ok: check" in out else "FAILED"}')
if 'ok: check' not in out:
    print(out)
    sys.exit(1)
