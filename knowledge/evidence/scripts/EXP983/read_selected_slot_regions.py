"""Read the eight persisted region selections in the four slot-bearing configurations."""
import json
import lzma
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / x) for x in ('EXP183', 'EXP192')]
from arrays import inputs, arrays
from virtual import recover

TAIL = struct.pack('<i2I2I', -1, 0, 0, 5, 5) + bytes.fromhex('fffeff00') + bytes(2) + struct.pack('<i', -1) + bytes(20)
COUNTED = lzma.decompress((BASE/'EXP980'/'checked.json.xz').read_bytes())
REGIONS = json.loads(COUNTED)


def cycle(E):
    paths = []
    for a, z in (E[0], E[0][::-1]):
        path = [a,z]
        for u,v in E[1:]:
            if path[-1] == u:
                path.append(v)
            elif path[-1] == v:
                path.append(u)
            else:
                break
        if len(path) == len(E)+1 and path[-1] == path[0]:
            paths.append(path)
    return paths


def read(b, p, count, expected_class):
    rows = []
    for _ in range(count):
        start = p
        tag, n = struct.unpack_from('<2H', b, p)
        assert tag == expected_class and n in (1,4)
        p += 4
        keys = struct.unpack_from(f'<{n}I', b, p)
        p += 4*n
        one, group, six = struct.unpack_from('<H2I', b, p)
        assert one == 1 and six == 6
        p += 10
        assert b[p:p+len(TAIL)] == TAIL
        p += len(TAIL)
        rows.append(dict(at=start,end=p,count=n,keys=keys,group=group,groupAt=p-len(TAIL)-8))
    assert struct.unpack_from('<I', b, p)[0] == 3
    return p, rows


def run(root, maps):
    f = next(q for q in inputs(root, maps) if q['sha'] == REGIONS[0]['file'])
    out = []
    for r in REGIONS:
        s = f['streams'][r['stream']]
        b = s['data']
        slot_end = r['end']+166
        zero, last, count = struct.unpack_from('<3I', b, slot_end)
        assert (zero,last,count) == (0,37,8)
        tag = struct.unpack_from('<H', b, slot_end+12)[0]
        assert tag == struct.unpack_from('<H', b, r['begin']+4)[0]+31
        stop, rows = read(b, slot_end+12, count, tag)
        negatives = []
        for d in (-1,1):
            try:
                read(b,slot_end+12,count+d,tag)
            except (AssertionError,struct.error):
                negatives.append(False)
            else:
                negatives.append(True)
        S = list(arrays(b, f['version']))
        V, _ = recover(b, f['version'], S)
        g, = [q for q in S+[v[0] for v in V] if q[0] == r['arrayAt']]
        for row in rows:
            members = r['groups'][row['group']]['members']
            assert len(members) == row['count']
            if row['count'] == 1:
                arc = g[4][members[0]['slot']]
                first, second = struct.unpack_from('<2I',b,arc[1])
                row.update(sourceP=first,secondWord=second)
                assert row['keys'] == (first,) and first != second
            else:
                assert row['group'] == r['slotMemberGroup'] and set(row['keys']) == {1,2,3,4}
                E = [m['ends'] for m in members]
                selected = [E[j-1] for j in row['keys']]
                row['cycle'] = cycle(selected)
                row['unpermutedCycle'] = cycle(E)
                assert row['cycle'] and not row['unpermutedCycle']
        assert sorted(q['group'] for q in rows) == list(range(29,37))
        out.append(dict(file=f['sha'],stream=r['stream'],code=f['version'],at=slot_end,end=stop,
                        shorterAndLongerClose=negatives,rows=rows))
    return out


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])), indent=2, sort_keys=True))
