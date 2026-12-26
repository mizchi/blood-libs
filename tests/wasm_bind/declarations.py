"""宣言の読み取りを、リポジトリの全パッケージで `blood map --sig` と照合する。"""
import collections
import glob
import json
import re
import subprocess
import sys

tool = sys.argv[1]
files = [f for f in glob.glob('pkgs/*/*.blood') if not f.endswith('package.blood')]
mine, reasons, file = collections.defaultdict(set), collections.Counter(), None
for line in subprocess.run([tool, "--list", *files], capture_output=True, text=True, check=True).stdout.splitlines():
    if line.startswith('== '):
        file = line[3:]
        continue
    if line.startswith('BROKEN'):
        sys.exit(f'{file}: {line}')
    kind, name, *rest = line.split(' ', 3)
    if kind != 'const':
        mine[file].add((kind, name))
        if len(rest) == 2 and rest[1]:
            reasons[re.sub('`[^`]*`', '`…`', rest[1])] += 1

theirs = collections.defaultdict(set)
kinds = {'fn': 'fn', 'struct': 'type', 'enum': 'type', 'service': 'service'}
seen = collections.Counter()
command = ['blood', 'map', '--sig', '--json', '--limit', '1000000', '--in', 'pkgs']
for sig in json.loads(subprocess.run(command, capture_output=True, text=True, check=True).stdout)['sigs']:
    seen[sig['kind'], sig['visibility']] += 1
    if sig['visibility'] == 'pub' and sig['kind'] in kinds:
        theirs[sig['file']].add((kinds[sig['kind']], sig['name']))
print(dict(seen))
differences = [(f, 'ours' if x in mine[f] else 'blood', *x) for f in files for x in sorted(mine[f] ^ theirs[f])]
for d in differences[:40]:
    print(*d)
print(f'{len(files)} files, {sum(map(len, mine.values()))} declarations, {len(differences)} differences')
for reason, n in reasons.most_common(25):
    print(n, reason)
