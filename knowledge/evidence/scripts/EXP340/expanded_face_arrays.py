"""EXP-340. Read bounding records in compressed display sections."""
import gzip
import hashlib
import json
import math
import struct
import subprocess
import sys
import zlib
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 190)]
from arrays import inputs, u32
from prefixes import arr, bounds_arrays, classify

BLAST = """const input=require('node:fs').readFileSync(0);
const result=require(process.argv[1]).blast(input,{maxOutput:134217728});
if(result.consumed!==input.length)throw Error('Implode tail');
process.stdout.write(result.data);"""


def expansion(s, p, reader):
    b = s['data']
    if s['type'] == 'DisplayLists__Zip':
        q = subprocess.run(['node', '-e', BLAST, str(reader/'src/container/blast.js')],
                           capture_output=True, input=b, check=True).stdout
    else:
        chunks = []
        for a, z, x, y in p['chunks']:
            piece = zlib.decompress(b[a+8:z])
            assert len(piece) == y-x
            chunks.append(piece)
        q = b''.join(chunks)
    assert hashlib.sha256(q).hexdigest() == p['digest']
    return q


def legacy_start(b, p, z):
    # EXP-117. Chainwheel can store two counted arrays before the bounds.
    q = arr(b, p, z, 12, 100)
    r = arr(b, q[0], z, 8, 8) if q else None
    return r[0] if r else p


def check_bounds(b, start, end, control=None):
    try:
        return bounds_arrays(b, start, end, control)
    except (AssertionError, struct.error):
        # A geometry span does not require an auxiliary record.
        return None


def floats(b, p, n):
    return struct.iter_unpack('<f', b[p:p+4*n])


def run(root, maps, reader, dest):
    rows = []
    c = defaultdict(Counter)
    for f in inputs(root, maps):
        code = f['version']
        for s in f['streams']:
            if s['type'] not in ('DisplayLists__Zip', 'DisplayLists__ZLB'):
                continue
            k = code, s['type']
            if not s['parts']:
                continue
            for j, section in enumerate(s['parts']):
                p = section['spans']
                geom = [(a, z) for a, z, kind, *_ in p if kind == 'displayGeometry']
                if not geom:
                    continue
                b = expansion(s, section, reader)
                xs = [a for a, _ in geom]
                c[k]['sections'] += 1
                for a, z in geom:
                    face = classify(b, a, z)
                    i = bisect_left(xs, z)
                    limit = xs[i] if i < len(xs) else len(b)
                    c[k]['faces'] += 1
                    spans = []
                    start = legacy_start(b, z, limit) if s['type'] == 'DisplayLists__Zip' else z
                    if start > z:
                        spans.append((z, start, 'legacyPreBoundsArrays'))
                    v = check_bounds(b, start, limit, face)
                    if v is None:
                        c[k]['withoutBounds'] += 1
                        continue
                    lo, hi, first, stop = v
                    c[k]['bounded'] += 1
                    c[k]['boundsShiftMinus2'] += bool(check_bounds(b, start-2, limit, face))
                    c[k]['boundsShiftPlus2'] += bool(check_bounds(b, start+2, limit, face))
                    spans.append((lo, hi, 'bounds'))
                    # The extrema of the stored f32 triangle positions are an independent check.
                    positions, n = arr(b, a, z, 4, 8)
                    _, nv = arr(b, positions, z, 12, 100)
                    assert nv == face[5]
                    mesh = list(struct.iter_unpack('<3f', b[positions+16:positions+16+nv*12]))
                    box = struct.unpack_from('<6d', b, lo+24)
                    dif = [abs(t-u) for t, u in zip(box, [max(v) for v in zip(*mesh)]+[min(v) for v in zip(*mesh)])]
                    c[k]['meshCornersWithin1Micrometre'] += max(dif) <= 1e-6
                    c[k]['storedBoxContainsVerticesWithin1Micrometre'] += all(
                        q <= u+1e-6 and q >= l-1e-6 for v in mesh for q,u,l in zip(v, box[:3], box[3:]))
                    if first is not None:
                        q, np = arr(b, first, limit, 8, 100)
                        x, nx = arr(b, q+4, limit, 12, 100)
                        y, ny = arr(b, x, limit, 12, 100)
                        assert q+4 <= x <= y <= stop
                        has_scalars = u32(b, y)
                        c[k]['withArrays'] += 1
                        c[k]['nonemptyPairs'] += np != 0
                        c[k]['nonemptyFirstTriples'] += nx != 0
                        c[k]['nonemptySecondTriples'] += ny != 0
                        c[k]['withScalarArrays'] += has_scalars
                        spans.extend(((first,q,'pairs'),(q,q+4,'arrayFlag'),(q+4,x,'firstTriples'),
                                      (x,y,'secondTriples'),(y,y+4,'scalarFlag')))
                        if has_scalars:
                            t, n1 = arr(b,y+4,stop,4,100)
                            u, n2 = arr(b,t,stop,4,100)
                            assert u == stop and nv == n1 == n2
                            vals = [list(floats(b, p+16, nv)) for p in (y+4,t)]
                            c[k]['finiteScalarPairs'] += all(math.isfinite(x[0]) for ar in vals for x in ar)
                            c[k]['scalarArrayPairsBitIdentical'] += b[y+20:t] == b[t+16:u]
                            spans.extend(((y+4,t,'firstScalars'),(t,stop,'secondScalars')))
                        assert stop == spans[-1][1]
                    rows.append([f['sha'],s['id'],j,code,a,z,limit,spans])
    raw = json.dumps(rows,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(byCodeAndStream=[[k,r] for k,r in sorted(c.items())],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
