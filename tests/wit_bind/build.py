"""公式の WIT の全 world から部品を組み立て、検証器に通し、その world に合うかを確かめる。

使い方: build.py dist/wit-bind WORK [NAME...]
WORK は codegen.py が作ったワークスペース。NAME (`t001` など) があれば、それだけを組み立てる。wasm-tools が要る。
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys

import cache

tool, work, *only = sys.argv[1:]
tool = os.path.abspath(tool)
work = os.path.abspath(work)
FEATURES = 'all'


def official(path, pick, here):
    """wasm-tools が自分で作った部品も、同じ world に合わないと言われるか。"""
    make = [
        ['wasm-tools', 'component', 'embed', '--dummy', path, '--all-features', *pick, '-o', 'dummy.wasm'],
        ['wasm-tools', 'component', 'new', 'dummy.wasm', '-o', 'dummy.component.wasm'],
        ['wasm-tools', 'component', 'targets', path, 'dummy.component.wasm', '--all-features', *pick],
    ]
    codes = [subprocess.run(step, cwd=here, capture_output=True).returncode for step in make]
    return codes[:2] == [0, 0] and codes[2] != 0


def one(line):
    name, path, *world = line.split()
    if (only and name not in only) or not os.path.isdir(f'{work}/{name}_glue'):
        return None
    here = f'{work}/build/{name}'
    shutil.rmtree(here, ignore_errors=True)
    os.makedirs(here)
    for kind in ('wit', 'user', 'glue'):
        shutil.copytree(f'{work}/{name}_{kind}', f'{here}/{name}_{kind}')
    open(f'{here}/workspace.blood', 'w').write(f'Workspace {{ members: ["{name}_wit", "{name}_user", "{name}_glue"], toolchain: "0.0.23" }}\n')
    pick = ['--world', *world] if world else []
    steps = [
        [tool, path, '--name', name, '--package', f'{name}_user', '--all-features', *pick, '--out', here, '--build', '--opt', 'z'],
        ['wasm-tools', 'validate', '--features', FEATURES, f'{here}/{name}.wasm'],
        ['wasm-tools', 'component', 'targets', path, f'{here}/{name}.wasm', '--all-features', *pick],
    ]
    for step in steps:
        r = subprocess.run(step, cwd=here, capture_output=True, text=True)
        if step[0] == tool:
            cache.forget(here)
        if r.returncode and step[1:3] == ['component', 'targets'] and official(path, pick, here):
            return name, '', '', '', 'official'
        if r.returncode:
            return name, os.path.basename(path), ' '.join(world), step[0].rsplit('/', 1)[-1] + ' ' + step[1], (r.stdout + r.stderr)[-1500:]
    return name, '', '', '', ''


cache.own()
lines = open(f'{work}/index.txt').read().splitlines()
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    done = [d for d in pool.map(one, lines) if d]
bad = [d for d in done if d[1]]
for name, path, world, step, why in bad:
    print(f'{name} {path} {world}: {step}\n{why}')
same = [d[0] for d in done if d[4] == 'official']
print(f'{len(done)} built, {len(bad)} wrong' + (f' ({", ".join(same)}: `component targets` refuses what wasm-tools makes as well)' if same else ''))
sys.exit(bool(bad))
