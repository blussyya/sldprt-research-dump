"""EXP-190. Check the display face counts before the strip arrays."""
import gzip
import hashlib
import json
import math
import struct
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP183'))
from arrays import inputs, u16, u32

BODY = b'\xff\xff\x01\x00\x14\x00uoTempBodyTessData_c'
FACE = b'\xff\xff\x01\x00\x14\x00uoTempFaceTessData_c'


def classify(b, a, end):
    count = u32(b, a+12)
    assert a+16+4*count <= end
    strips = struct.unpack_from(f'<{count}I', b, a+16)
    assert count and min(strips) >= 3
    triangle_count = sum(strips)-2*count
    late = u16(b, a-10) == 0
    p = a-(40 if late else 8)
    observed, n = struct.unpack_from('<II', b, p)
    assert (observed, n) == (triangle_count, count)
    if late:
        assert u32(b, p+8) == 1
    q = p-2
    old = p-len(FACE)
    declared = b[old:p] == FACE
    if declared:
        q = old
    else:
        assert 0x8000 < u16(b, q) < 0x7fff+0x8000
    return [a, q, p, count, triangle_count, sum(strips), late, declared]


def arr(b, a, end, stride, cid):
    if a+16 <= end:
        w = struct.unpack_from('<4I', b, a)
        z = a+16+stride*w[3]
        if w[:3] == (stride, cid, 2) and z <= end:
            return z, w[3]
    return None


def bounds_arrays(b, a, z, face):
    if a+92 > z:
        return None
    cx, cy, cz, m1, m2, m3, l1, l2, l3, r = struct.unpack_from('<10d', b, a+12)
    c, hi, lo = (cx, cy, cz), (m1, m2, m3), (l1, l2, l3)
    assert all(math.isfinite(j) for j in (*c, *hi, *lo, r))
    assert all(v <= w for v, w in zip(lo, hi)) and r >= 0
    assert math.dist(c, [(x+y)/2 for x,y in zip(hi, lo)]) <= 1e-12
    assert abs(r-math.dist(c, hi)) <= 1e-12
    first = arr(b, a+132, z, 8, 100)
    if not first:
        return [a+12, a+92, None, None]
    p, _ = first
    assert u32(b, p) == 1
    pos = arr(b, p+4, z, 12, 100)
    normal = arr(b, pos[0], z, 12, 100) if pos else None
    assert pos and normal
    p, _ = normal
    assert p+4 <= z
    scalar = u32(b, p)
    stop = p+4
    assert scalar in (0, 1)
    if scalar:
        for _ in range(2):
            t = arr(b, stop, z, 4, 100)
            assert t and t[1] == face[5]
            stop = t[0]
    return [a+12, a+92, a+132, stop]


def check_stream(b, spans, counts, allow_arrays=True):
    geom = [(a,z) for a,z,kind,*_ in spans if kind == 'displayGeometry']
    if not geom:
        counts['noFaces'] += 1
        return None
    rec = [classify(b, a,z) for a,z in geom]
    counts['faceStreams'] += 1
    counts['faces'] += len(rec)
    counts['late'] += sum(r[6] for r in rec)
    counts['declarations'] += sum(r[7] for r in rec)
    counts['smallFalsePositives'] += sum(
        r[6] and (u32(b, r[0]-8), u32(b, r[0]-4)) == (r[4], r[3]) for r in rec)
    counts['reversedCountMatches'] += sum(r[3] == r[4] for r in rec)
    assert rec[0][7] and not any(r[7] for r in rec[1:])
    start = rec[0][1]-2-len(BODY)
    assert start >= 2 and b[start:start+len(BODY)] == BODY
    nb = u16(b, start-2)
    assert nb
    n = u16(b, start+len(BODY))
    assert n
    bodies = [[start-2, rec[0][1], 0, n]]
    body_tag = None
    s = n
    for _ in range(nb-1):
        assert s < len(rec)
        x = rec[s][1]
        observed, n = struct.unpack_from('<HH', b, x-4)
        assert observed & 0x8000 and n
        if body_tag:
            assert observed == body_tag
        body_tag = observed
        bodies.append([x-4, x, s, n])
        s += n
    assert s == len(geom)
    assert len({u16(b,r[1]) for r in rec[1:]}) <= 1
    counts['bodies'] += len(bodies)
    counts['moreThanOneBody'] += len(bodies)>1
    counts['bodyPrefixBytes'] += sum(z-a for a,z,*_ in bodies)
    counts['facePrefixBytes'] += sum(p+8-q for _,q,p,*_ in rec)
    out = set((a,z) for a,z,k,*_ in spans if k == 'outside')
    data = []
    # Leave the late 30 bytes and untested bounding fields outside the parsed ranges.
    for a,q,p,*_ in rec:
        assert any(s <= q < p+8 <= z for s,z in out)
    for a,z,*_ in bodies:
        assert any(s <= a < z <= e for s,e in out)
    for j, (_,end) in enumerate(geom):
        outside = next((z for a,z in out if a==end), None)
        if not outside:
            continue
        if not allow_arrays:
            continue
        try:
            row = bounds_arrays(b, end, outside, rec[j])
        except (AssertionError, struct.error):
            counts['boundsOrAuxiliaryRejections'] += 1
            continue
        if row is None:
            continue
        a,z,ax,az = row
        data.append(row)
        counts['boundBytes'] += z-a
        if ax is not None:
            counts['arrayBytes'] += az-ax
            counts['arrays'] += 1
    check = [(a,z) for a,z,*_ in bodies] + [(q,p+8) for _,q,p,*_ in rec]
    for a,z,p,q in data:
        check.append((a,z))
        if p is not None:
            check.append((p,q))
    last = 0
    for a,z in sorted(check):
        assert last <= a < z and any(x <= a and z <= y for x,y in out)
        last = z
    return [bodies, rec, data]


def run(root, maps, reader, dest):
    counts, failures, raw = defaultdict(Counter), [], []
    for f in inputs(root, maps):
        d, code = f['sha'][:8], f['version']
        for s in f['streams']:
            b, i = s['data'], s['id']
            if s['type'] == 'DisplayLists':
                work = [(None, b, s['spans'])]
            elif s['type'] == 'DisplayLists__Zip':
                helper = ("const input=require('node:fs').readFileSync(0);"
                          "const blast=require(process.argv[1]).blast;"
                          "const {data,consumed}=blast(input,{maxOutput:134217728});"
                          "if(consumed!==input.length)throw Error('Implode tail');"
                          "process.stdout.write(data);")
                payload = subprocess.run(
                    ['node','-e',helper,str((reader/'src/container/blast.js').resolve())],
                    input=b, capture_output=True, check=True).stdout
                assert len(s['parts']) == 1 and hashlib.sha256(payload).hexdigest() == s['parts'][0]['digest']
                work = [(0,payload,s['parts'][0]['spans'])]
            elif s['type'] == 'DisplayLists__ZLB':
                work = []
                for j,p in enumerate(s['parts']):
                    raw_bytes = b''.join(zlib.decompress(b[x+8:y]) for x,y,*_ in p['chunks'])
                    assert hashlib.sha256(raw_bytes).hexdigest() == p['digest']
                    work.append((j,raw_bytes,p['spans']))
            else:
                continue
            for j, data, spans in work:
                c = counts[(s['type'],code)]
                try:
                    mapped = check_stream(data, spans, c, allow_arrays=j is None)
                except (AssertionError, struct.error) as e:
                    import traceback
                    line = traceback.extract_tb(e.__traceback__)[-1].lineno
                    failures.append([d,i,j,code,line])
                    continue
                if mapped:
                    raw.append([d,i,j,*mapped])
    v=json.dumps(raw, separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(v, mtime=0))
    print(json.dumps(dict(byFamilyAndCode=[[s,c,v] for (s,c),v in sorted(counts.items())],
                          failures=failures,rangesSHA256=hashlib.sha256(v).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
