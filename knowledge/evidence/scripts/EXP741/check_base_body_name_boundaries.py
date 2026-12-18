from collections import Counter, defaultdict
import json
import struct
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / f'EXP{n}') for n in (183, 191, 203)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from manager import string

cases = defaultdict(dict)
for row in json.loads(Path(sys.argv[3]).read_text())['edgeEnds']:
    if row[0] == 'baseBodyNamedImport':
        cases[row[1]][row[3]] = row
count = Counter()
rows = []
fields = []
tag = b'\xff\xff\x01\x00\x0c\x00moBaseBody_c'
for fixture in inputs(Path(sys.argv[1]), Path(sys.argv[2])):
    d, c = fixture['sha'][:8], fixture['version']
    if d not in cases:
        continue
    words = next((s for s in fixture['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
    indexed = {(int(n.get('id')), n.get('Name')): n.tag for n in xml(words) if n.get('id') and n.get('Name')}
    for stream in fixture['streams']:
        if stream['type'] != 'Config-N-ResolvedFeatures':
            continue
        b, i = stream['data'], stream['id']
        try:
            nodes = sorted((p, fid, name, indexed[fid, name])
                           for p, _, fid, name in candidates(b, features_tag(b)) if (fid, name) in indexed)
        except (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error):
            continue
        for at, row in cases[d].items():
            _, _, _, _, fid, start, spec, tail, copy, end, length, equal, pad, next_class, rest = row
            if not equal or pad is None or b[at:at + len(tag)] != tag:
                continue
            node_at = at + len(tag)
            owned = [(p, name) for p, n, name, _ in nodes if n == fid and p == node_at]
            if len(owned) != 1:
                continue
            after, text = string(b, copy)
            prefix = b[tail:copy]
            if after != end or len(text) != length or text != owned[0][1] or prefix != b'\xff\xfe\xff\x00\x01\x00\x00\x00':
                continue
            target = end + pad
            if b[end:target].strip(b'\0'):
                continue
            if next_class is None:
                if target != len(b):
                    continue
                following = None
                count['reachesStreamEnd'] += 1
            else:
                if b[target:target + 2] == b'\xff\xff':
                    width = struct.unpack_from('<H', b, target + 4)[0] + 6
                else:
                    width = 2
                found = [(p, n, k) for p, n, _, k in nodes if p == target + width]
                if len(found) != 1:
                    continue
                following = found[0]
                count['reachesIndexedNextNode'] += 1
            count['bodyNamesMatch'] += 1
            count['code' + str(c)] += 1
            rows.append([d, i, c, at, node_at, fid, start, spec, tail, copy, end, length, pad, following])
            fields.append([d, i, c, [[at, node_at, 'baseBodyImport.literalClass'],
                                     [tail, tail + 4, 'baseBodyImport.emptyCString'],
                                     [tail + 4, copy, 'baseBodyImport.nameCount'],
                                     [copy, end, 'baseBodyImport.storedNameCopy']]])
print(json.dumps(dict(counts=count, rows=sorted(rows), fields=sorted(fields)), indent=2, sort_keys=True))
