"""WIT の読み取りを、wit-parser の試験（正しい例の JSON と、誤りの例）および `wasm-tools component wit --json` と照合する。

使い方: wit.py TOOL WASM_TOOLS_SOURCE [--wasm-tools PROGRAM DIR...]
"""
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import sys


class Theirs:
    """wit-parser の JSON を、`wit-bind --print` と同じ形の文にする。"""

    def __init__(self, data):
        self.data = data

    def interface(self, n):
        i = self.data['interfaces'][n]
        name, _, version = self.data['packages'][i['package']]['name'].partition('@')
        return f"{name}/{i['name']}" + (f'@{version}' if version else '') if i['name'] else ''

    def ty(self, t):
        if isinstance(t, str):
            return t
        d = self.data['types'][t]
        return d['name'] or self.kind(d['kind'])

    def opt(self, t):
        return '_' if t is None else self.ty(t)

    def kind(self, k):
        name, v = (k, None) if isinstance(k, str) else next(iter(k.items()))
        if name == 'handle':
            (how, t), = v.items()
            return f'{how}<{self.ty(t)}>'
        if name in ('list', 'option'):
            return f'{name}<{self.ty(v)}>'
        if name in ('fixed-length-list', 'map'):
            a, b = v
            return f'list<{self.ty(a)}, {b}>' if name != 'map' else f'map<{self.ty(a)}, {self.ty(b)}>'
        if name == 'result':
            ok, err = v['ok'], v['err']
            if ok is None and err is None:
                return 'result'
            return f'result<{self.opt(ok)}>' if err is None else f'result<{self.opt(ok)}, {self.ty(err)}>'
        if name == 'tuple':
            return f"tuple<{', '.join(map(self.ty, v['types']))}>"
        if name in ('stream', 'future'):
            return name if v is None else f'{name}<{self.ty(v)}>'
        if name == 'type':
            return self.ty(v)
        raise ValueError(k)

    def define(self, n, indent):
        d = self.data['types'][n]
        name, k = d['name'], d['kind']
        what, v = (k, None) if isinstance(k, str) else next(iter(k.items()))
        def braces(parts):
            return [f'{indent}{what} {name} {{ {", ".join(parts)} }}']
        if what == 'resource':
            return [f'{indent}resource {name}']
        if what == 'record':
            return braces(f"{f['name']}: {self.ty(f['type'])}" for f in v['fields'])
        if what == 'flags':
            return braces(f['name'] for f in v['flags'])
        if what == 'enum':
            return braces(c['name'] for c in v['cases'])
        if what == 'variant':
            return braces(c['name'] + (f"({self.ty(c['type'])})" if c['type'] is not None else '') for c in v['cases'])
        origin = ''
        if what == 'type' and not isinstance(v, str):
            other = self.data['types'][v]
            if other['name'] and other['owner'] != d['owner'] and 'interface' in (other['owner'] or {}):
                origin = self.interface(other['owner']['interface']) + '.'
        return [f'{indent}{name} = {origin}{self.kind(k)}']

    def function(self, f):
        kind = f['kind'] if isinstance(f['kind'], str) else next(iter(f['kind']))
        params = ', '.join(f"{p['name']}: {self.ty(p['type'])}" for p in f['params'])
        result = '' if f.get('result') is None else f" -> {self.ty(f['result'])}"
        return f"{'async ' if kind.startswith('async') else ''}{f['name']}({params}){result}"

    def members(self, n, indent):
        i = self.data['interfaces'][n]
        out = [line for t in i['types'].values() for line in self.define(t, indent)]
        return out + [f'{indent}func {self.function(f)}' for f in i['functions'].values()]

    def blocks(self):
        out = {}
        for p in self.data['packages']:
            out[f"package {p['name']}"] = []
            for n in p['interfaces'].values():
                out[f'interface {self.interface(n)}'] = self.members(n, '  ')
            for name, n in p['worlds'].items():
                w = self.data['worlds'][n]
                lines = out[f"world {p['name'].partition('@')[0]}/{name}"] = []
                for what in ('import', 'export'):
                    for key, item in w[what + 's'].items():
                        (kind, v), = item.items()
                        if kind == 'function':
                            lines.append(f'  {what} func {self.function(v)}')
                        elif kind == 'type':
                            lines += self.define(v, f'  {what} type ')
                        else:
                            v = v['id']
                            named = self.data['interfaces'][v]['name']
                            if re.fullmatch(r'interface-\d+', key):
                                lines.append(f'  {what} interface {self.interface(v)}')
                            else:
                                lines.append(f'  {what} interface {key}' + (f' as {self.interface(v)}' if named else ''))
                            if not named:
                                lines += self.members(v, '    ')
        return out


def ours(text):
    out, block = {}, None
    for line in text.splitlines():
        if line.startswith('  '):
            block.append(line)
        else:
            block = out[line] = []
    return out


def tidy(lines):
    """型の並びは意味を持たないので、続いている所だけ名前順にする。"""
    out, run = [], []
    for line in [*lines, None]:
        if line is not None and re.match(r' +(import type )?(\S+ = |record |flags |enum |variant |resource )', line):
            run.append(line)
            continue
        out += sorted(run)
        run = []
        if line is not None:
            out.append(line)
    return out


def compare(name, mine, data):
    a, b = ours(mine), Theirs(data).blocks()
    bad = []
    for key in sorted(set(a) | set(b)):
        x, y = tidy(a.get(key, ['missing'])), tidy(b.get(key, ['missing']))
        if x != y:
            bad.append(f'{name}: {key}\n' + '\n'.join([f'  - {l}' for l in y if l not in x] + [f'  + {l}' for l in x if l not in y] or ['  another order']))
    return bad


def run(tool, paths, *options):
    out = subprocess.run([tool, *options, *paths], capture_output=True, text=True).stdout
    parts = re.split(r'^== (.*)\n', out, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


def main():
    tool, source, *rest = sys.argv[1:]
    ui = os.path.join(source, 'crates/wit-parser/tests/ui')
    # 符号化した WIT は読まない。
    skipped = {'kinds-of-deps', 'simple-wasm-text.wat'}
    good = [p for p in sorted(glob.glob(ui + '/*')) if not p.endswith(('.json', '.md', 'parse-fail')) and os.path.basename(p) not in skipped]
    wrong = [p for p in sorted(glob.glob(ui + '/parse-fail/*')) if not p.endswith(('.result', '.md'))]
    failed = []
    texts = run(tool, good, '--print', '--features', 'active')
    for p in good:
        if texts[p].startswith('error'):
            failed.append(texts[p])
        else:
            failed += compare(os.path.basename(p), texts[p], json.load(open(re.sub(r'\.wit$', '', p) + '.wit.json')))
    accepted = [p for p, text in run(tool, wrong, '--print', '--features', 'active').items() if not text.startswith('error')]
    print(f'wit-parser: {len(good)} good, {len(failed)} differ; {len(wrong)} wrong, {len(accepted)} accepted')
    for p in accepted:
        print('  accepted', os.path.basename(p), '|', open((p if p.endswith('.wit') else p + '.wit') + '.result').readline().strip())
    if '--wasm-tools' in rest:
        _, program, *dirs = rest
        files = [p for d in dirs for p in sorted(glob.glob(d + '/**/*.wit', recursive=True)) if '/deps/' not in p]
        # フォルダーで 1 つの単位になるものは、フォルダーを渡す。
        files = sorted({os.path.dirname(p) if os.path.isdir(os.path.dirname(p) + '/deps') or len(glob.glob(os.path.dirname(p) + '/*.wit')) > 1 and 'codegen/' not in p.split('tests/')[-1] else p for p in files})
        def theirs(p):
            r = subprocess.run([program, 'component', 'wit', '--json', '--all-features', p], capture_output=True, text=True)
            return p, r.returncode, r.stdout, r.stderr
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results = list(pool.map(theirs, files))
        texts = run(tool, files, '--print', '--all-features')
        n = 0
        for p, code, out, err in results:
            n += 1
            if code:
                if not texts[p].startswith('error'):
                    failed.append(f'{p}: accepted, but wasm-tools says {err.strip()}')
            elif texts[p].startswith('error'):
                failed.append(texts[p])
            else:
                failed += compare(p, texts[p], json.loads(out))
        print(f'wasm-tools: {n} packages')
    for f in failed:
        print(f)
    sys.exit(bool(failed or accepted))


main()
