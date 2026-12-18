"""Read counted region members and check the source sketch links."""
from pathlib import Path
import collections
import itertools
import json
import math
import os
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{i}') for i in (183, 192)]
from arrays import inputs, arrays, u16
from virtual import recover

TOL = 1e-9
TARGET = 'c613782bfd23016198567037c323ae95adf4b5f1fe8bfc4df20ea5392f201782'
ANCHORS = {12:262701, 18:262907, 24:267819, 30:264062}


def closed(edges):
    if not edges or any(e is None for e in edges):
        return None
    adjacency = collections.defaultdict(list)
    for a, b in edges:
        adjacency[a].append(b)
        adjacency[b].append(a)
    if any(len(v) != 2 for v in adjacency.values()):
        return False
    seen, todo = set(), [next(iter(adjacency))]
    while todo:
        j = todo.pop()
        if j in seen:
            continue
        seen.add(j)
        todo.extend(adjacency[j])
    return len(seen) == len(adjacency)


def run(root, maps, coordinates=False):
    f = next(f for f in inputs(root, maps) if f['sha'] == TARGET)
    slot_file = json.loads((BASE / 'EXP876' / 'original.json').read_text())['rows']
    slots = {q['stream']: q for q in slot_file if q['file'] == TARGET}
    out = []
    for i, a in ANCHORS.items():
        b = f['streams'][i]['data']
        slot = slots[i]
        A = list(arrays(b, f['version']))
        V, _ = recover(b, f['version'], A)
        _, _, pts, lines, arcs, _ = next(r for r in A+[q[0] for q in V] if r[0] == slot['sketch'])
        xy = [struct.unpack_from('<2d', b, q[3]+2) for q in pts]
        L, C = (slot['handles'][j][0] for j in (0, 4))
        array, count = struct.unpack_from('<2H', b, a-4)
        assert count == 38 and u16(b, a+2) == array
        group_tag = u16(b, a)
        p, groups = a, []
        for _ in range(count):
            g, bank, n = struct.unpack_from('<3H', b, p)
            assert g == group_tag and bank == array and n in (1,4,7,8)
            names = []
            for j in range(n):
                q = p+6+12*j
                kind, ordinal, minus_one, zero = struct.unpack_from('<2H2I', b, q)
                assert minus_one == 0xffffffff and zero == 0 and kind in (L,C)
                name = 'line' if kind == L else 'arc'
                source = lines if kind == L else arcs
                endpoints = lambda r: struct.unpack_from('<2H', b, r[3])
                row = source[ordinal] if ordinal < len(source) else None
                names.append(dict(at=q, kind=name, slot=ordinal, ends=endpoints(row) if row else None,
                    center=(u16(b,row[2]) if row and kind==C else None),
                    leftShift=endpoints(source[ordinal-1]) if 0 < ordinal <= len(source) else None,
                    rightShift=endpoints(source[ordinal+1]) if ordinal+1 < len(source) else None))
            edges = [q['ends'] for q in names]
            all_known = all(e is not None for e in edges)
            cs = [q for q in names if q['kind'] == 'arc']
            ls = [q for q in names if q['kind'] == 'line']
            tangents = []
            for x, y in itertools.combinations(cs, 2):
                for u in x['ends']:
                    for v in y['ends']:
                        uv = [w-z for z,w in zip(xy[u],xy[v])]
                        length = math.hypot(*uv)
                        if length <= TOL:
                            continue
                        error = max(abs(sum((a-c)*d for a,c,d in zip(xy[e],xy[k],uv)))/length
                                    for e,k in ((u,x['center']),(v,y['center'])))
                        if error <= TOL:
                            tangents.append((u,v,error))
            fits = []
            if ls and cs:
                for t in itertools.combinations(tangents, len(ls)):
                    if closed([q['ends'] for q in cs]+[x[:2] for x in t]):
                        fits.append(t)
            record = dict(at=p, count=n, members=names, end=p+6+12*n, checkedClosure=closed(edges),
                          allKnown=all_known, impliedTangents=fits,
                          shiftedClosure=[closed([q[key] for q in names]) for key in ('leftShift','rightShift')])
            if coordinates:
                record['analytic'] = [
                    dict(kind=q['kind'], ends=[xy[x] for x in q['ends']] if q['ends'] else None,
                         center=xy[q['center']] if q['center'] is not None else None,
                         radius=math.dist(xy[q['center']],xy[q['ends'][0]]) if q['center'] is not None else None,
                         sourceKeys=list(struct.unpack_from('<2I', b, (arcs if q['kind']=='arc' else lines)[q['slot']][1]))
                         if q['ends'] is not None else None)
                    for q in names
                ]
            groups.append(record)
            p += 6+12*n
        assert p+30 == slot['start']-22 and b[p:p+18] == bytes(18)
        trailer = struct.unpack_from('<3I', b, p+18)
        assert trailer == (29,1,28)
        part = [q['members'] for q in groups]
        target = {tuple(u) for u in slot['handles'][2:]}
        matched = [i for i,G in enumerate(part) if {(L if q['kind']=='line' else C,q['slot']) for q in G} == target]
        assert len(matched)==1
        out.append(dict(file=TARGET,stream=i,code=f['version'],sketch=slot['owner'],arrayAt=slot['sketch'],
                        begin=a-4,end=p+30,trailer=trailer,lengths=[len(pts),len(lines),len(arcs)],
                        slotMemberGroup=matched[0],groups=groups))
    return out


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:]),coordinates=os.environ.get('NATIVE_POINTS')=='1'), indent=2, sort_keys=True))
