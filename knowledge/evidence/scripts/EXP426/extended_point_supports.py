"""EXP-426. Join the extended point coordinates to line and arc supports."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 192)]
from arrays import inputs, u16, u32
from virtual import line_distance


def pair(b,p):
    return struct.unpack_from('<2d', b, p)


def point(b,r):
    return pair(b,r[4]+2)


def examine(b, rows):
    pts = [r for r in rows if r[0] == 'point']
    loc = [point(b, r) for r in pts]
    lines = [r for r in rows if r[0] == 'line']
    arcs = [r for r in rows if r[0] == 'arc']
    for j, r in enumerate(pts):
        if r[1] != 'x':
            continue
        p = loc[j]
        refs = [pair(b, r[2] + k) for k in (106, 122)]
        candidates = []
        for q in refs:
            slots = {i for i, xy in enumerate(loc) if i != j and math.dist(q, xy) <= 1e-9}
            checks = []
            for kind, records in (('line', lines), ('arc', arcs)):
                for index, (_, _, _, end, data, tail, *_) in enumerate(records):
                    if u32(b, tail) & 1:
                        continue
                    a, z = struct.unpack_from('<2H', b, data)
                    if not slots.intersection({a,z}):
                        continue
                    A, Z = loc[a], loc[z]
                    if kind == 'line':
                        ok = math.dist(A,Z)>1e-9 and line_distance(A,Z,p)<=1e-9
                    else:
                        O = loc[u16(b,end)]
                        radius = math.dist(A,O)
                        ok = radius>1e-9 and abs(math.dist(p,O)-radius)<=1e-9
                    if ok:
                        checks.append([kind, index])
            candidates.append([sorted(slots),checks])
        yield [r[2], j, u16(b,r[4]), math.dist(*refs)<=1e-9, candidates]


def run(root,maps,infile,outfile):
    requested = {(d,i): (a,rows) for d,i,c,a,z,np,nl,na,rows
                 in json.loads(gzip.decompress(infile.read_bytes()))}
    result,counts = [],Counter()
    for f in inputs(root,maps):
        d=f['sha']
        for s in f['streams']:
            key=(d,s['id'])
            if key not in requested:
                continue
            a,rows=requested.pop(key)
            for off,j,t,eq,checks in examine(s['data'],rows):
                counts['tested']+=1
                counts['sameAnchors']+=eq
                counts['bothAnchorsHaveSupport']+=all(c for _,c in checks)
                kinds=[{x[0] for x in c} for _,c in checks]
                counts['differentLineArc']+=(not eq and kinds==[{'line'},{'arc'}])
                counts['differentTwoLines']+=(not eq and kinds==[{'line'},{'line'}] and
                                             checks[0][1]!=checks[1][1])
                counts['sameBothLineArc']+=(eq and kinds==[{'line','arc'},{'line','arc'}])
                result.append([d,s['id'],a,off,j,t,eq,checks])
    if requested:
        raise ValueError('Input list not found')
    raw=json.dumps(sorted(result),separators=(',',':')).encode()
    outfile.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=counts,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
