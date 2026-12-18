"""EXP-906. Read counted sheet-body entries and their atom links."""
from pathlib import Path
import collections
import json
import re
import struct
import sys

P = Path(__file__).resolve().parents[1]
for n in (183, 192, 195):
    sys.path.insert(0, str(P / f'EXP{n}'))
from parameters import candidates, features_tag, inputs

BODY = b'moPerBodySheetMetalDataNew_c'
CHILD = b'moSheetMetal_c'
NAMES = ('Sheet-Metal', 'Tôlerie', 'Листовой металл')


def declaration(s):
    return struct.pack('<3H', 0xffff, 1, len(s)) + s


def read(root, maps):
    populations = collections.Counter()
    results = []
    for f in inputs(root, maps):
        populations['parts'] += 1
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            populations['streams'] += 1
            b = s['data']
            for m in re.finditer(re.escape(declaration(BODY)), b):
                start, end = m.span()
                child = end + 10
                assert b[child:child+len(declaration(CHILD))] == declaration(CHILD)
                first = child + len(declaration(CHILD))
                n, outer = struct.unpack_from('<II', b, start-8)
                mode, initial, owner = struct.unpack_from('<HII', b, end)
                assert mode == 0 and outer == initial and n > 1
                features = list(candidates(b, features_tag(b)))
                selected = [q for q in features if q[0] >= first and q[3].startswith(NAMES)]
                assert len(selected) == n and selected[0][0] == first
                rows = [dict(header=start, feature=first, template=selected[0][2],
                             parents=[], atom=initial, owner=owner,
                             path='literal', ownerAt=end+6, atomAt=end+2)]
                shared = set()
                controls = collections.Counter()
                early = [q for q in features if q[0] < first]
                assert sum(q[2] == owner for q in early) == 1
                for a, _, template, _ in selected[1:]:
                    dest, target, child_tag = struct.unpack_from('<IIH', b, a-10)
                    choices = []
                    for k in range(33):
                        t = a-14-4*k
                        tag, m = struct.unpack_from('<HH', b, t)
                        if tag + 2 == child_tag and 0x8000 <= tag < 0xfffd and m == k:
                            choices.append((t,tag, k))
                    (t, tag, k), = choices
                    shared.add((tag,child_tag))
                    for shift in (-2, 2):
                        tag2, k2 = struct.unpack_from('<HH', b, t+shift)
                        controls[f'{shift:+d}'] += (tag2 == tag and k2 == k)
                    parents = list(struct.unpack_from(f'<{k}I', b, t+4))
                    assert t+4+4*k == a-10 and 0 < dest < 0xffff
                    assert sum(q[0] < a and q[2] == target for q in features) >= 1
                    rows.append(dict(header=t, feature=a, template=template,
                                     parents=parents, atom=dest, owner=target,
                                     path='short', ownerAt=a-6, atomAt=a-10))
                assert len(shared) == 1
                atom_rows = {r['atom']:r for r in rows}
                assert len(atom_rows) == len(rows)
                extras = []
                def visit(r, active):
                    assert r['atom'] not in active
                    for p in r['parents']:
                        if p in atom_rows:
                            visit(atom_rows[p], active | {r['atom']})
                        else:
                            extras.append(p)
                for r in rows:
                    visit(r,set())
                # This field grammar does not establish the meaning of every parent slot.
                results.append(dict(file=f['sha'],save=f['version'],stream=s['id'],
                                    countAt=start-8, count=n, firstAtomAt=start-4,
                                    firstClassEnd=end, childClass=child,
                                    classOffset=start, shortTags=list(shared)[0],
                                    sameClassShiftControls=dict(controls),
                                    unmatchedParentAtoms=sorted(set(extras)), rows=rows))
    return dict(populations=populations,
                lists=sorted(results,key=lambda x:(x['file'],x['stream'],x['classOffset'])))


if __name__ == '__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
