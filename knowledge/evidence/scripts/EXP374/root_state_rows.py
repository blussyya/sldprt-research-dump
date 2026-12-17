"""EXP-374. Check the first counted visual-state attribute."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP370'))
from root_visual_component import inputs, views


def layout(b, a):
    if a < 0 or a + 4 > len(b):
        return
    n, = struct.unpack_from('<I', b, a)
    p = a + 4
    q = p + n * 12
    if not n or q + 4 > len(b) or b[q:q + 4] != bytes(4):
        return
    fields = tuple(struct.iter_unpack('<3I', b[p:q]))
    if not all(row[2] == 1 for row in fields):
        return
    return p, q, fields


def main(fixtures, maps, roots, keys, out):
    bounds = json.loads(gzip.decompress(roots.read_bytes()))
    wanted = {(d, i, j): found[2] for d, i, j, _, _, found in bounds if found}
    raw = json.loads(gzip.decompress(keys.read_bytes()))
    kb = {(d, i, j): names for d, i, j, _, _, _, _, _, _, _, names in raw}
    c = defaultdict(Counter)
    rows = []
    for f in inputs(fixtures, maps):
        d, code = f['sha'], f['version']
        for s in f['streams']:
            for j, b in views(s):
                k = (d, s['id'], j)
                if k not in wanted:
                    continue
                x = wanted.pop(k)
                n = c[code]
                names = {struct.unpack_from('<I', b, p)[0] for p, _, _ in kb[k]}
                n['roots'] += 1
                tab = layout(b, x)
                if not tab:
                    continue
                a, z, state = tab
                n['stateTables'] += 1
                n['rows'] += len(state)
                n['firstNamed'] += sum(r[0] in names for r in state)
                n['secondNamed'] += sum(r[1] in names for r in state)
                n['secondSix'] += sum(r[1] == 6 for r in state)
                n['shifted'] += sum(layout(b, x + h) is not None for h in (-2, 2))
                n['nextClassTagCandidate'] += z + 6 <= len(b) and struct.unpack_from('<H', b, z + 4)[0] >= 0x8000
                rows.append([d, s['id'], j, code, x, a, z, z + 4])
    assert not wanted
    data = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(data, mtime=0))
    total = Counter()
    for n in c.values():
        total.update(n)
    print(json.dumps(dict(totals=total, byCode=c, rangesSHA256=hashlib.sha256(data).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
