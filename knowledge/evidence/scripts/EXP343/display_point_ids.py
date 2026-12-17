"""EXP-343. Read counted display point IDs and compare their coordinates."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,190)]
from arrays import inputs,u32
from prefixes import arr

MARK=re.compile(bytes.fromhex('01000000ffffffff'))
NMAX=2048


def vertex_set(b,spans):
    coords=set()
    for a,z,kind,*_ in spans:
        if kind!='displayGeometry':
            continue
        p,_=arr(b,a,z,4,8)
        q,_=arr(b,p,z,12,100)
        coords.update(struct.iter_unpack('<3f',b[p+16:q]))
    return coords


def candidate(b,a,q,n):
    if a<0 or u32(b,a)!=n or u32(b,a+4)!=0:
        return None
    rows=list(struct.iter_unpack('<I3d',b[a+8:q]))
    assert len(rows)==n
    ids=set()
    for v,x,y,z in rows:
        if not 0<v<0x1000000 or v in ids or any(not math.isfinite(t) or abs(t)>1e3 or 0<abs(t)<1e-65
                                                 for t in (x,y,z)):
            return None
        ids.add(v)
    return rows


def main(root,maps,dest):
    ranges=[]
    c=defaultdict(Counter)
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        for s in f['streams']:
            if s['type']!='DisplayLists':
                continue
            b=s['data']
            matches={}
            width=16 if code>=16000 else 0
            for m in MARK.finditer(b):
                q=m.start()-width
                if q<64 or (width and b[q:q+12]!=bytes(12)):
                    continue
                for n in range(2,min((q-8)//28,NMAX)+1):
                    a=q-8-28*n
                    records=candidate(b,a,q,n)
                    if records is None:
                        continue
                    matches.setdefault(a,[]).append((q,m.end(),records))
            if not matches:
                continue
            c[code]['streamsWithCandidates']+=1
            mesh=vertex_set(b,s['spans'])
            p0=0
            for a,ans in sorted(matches.items()):
                if len(ans)!=1:
                    c[code]['ambiguousStarts']+=1
                    continue
                q,z,records=ans[0]
                if a<p0:
                    c[code]['overlap']+=1
                    continue
                p0=z
                n=len(records)
                c[code]['tables']+=1
                c[code]['rows']+=n
                c[code]['zeroCoordinates']+=sum(x==y==z0==0 for _,x,y,z0 in records)
                for v,x,y,z0 in records:
                    point=(x,y,z0)
                    narrow=struct.unpack('<3f',struct.pack('<3f',*point))
                    nonzero=point!=(0,0,0)
                    c[code]['correspondingF32DisplayPositions']+=narrow in mesh
                    c[code]['exactF32DisplayPositions']+=point in mesh
                    c[code]['nonzeroPositions']+=nonzero
                    c[code]['nonzeroF32DisplayMatches']+=nonzero and narrow in mesh
                    c[code]['nonzeroAlreadyAtF32Precision']+=nonzero and point==narrow
                    control=struct.unpack('<3f',struct.pack('<3f',x+0.001,y,z0))
                    c[code]['nonzeroShiftedXOneMillimetreMatches']+=nonzero and control in mesh
                c[code]['rowsWithReadableMesh']+=n if mesh else 0
                c[code]['rowsWithShiftedHeader']+=sum(candidate(b,a+d,q+d,n) is not None for d in (-2,2))
                c[code]['extendedTables']+=bool(width)
                ranges.append([sha,s['id'],code,a,q,z,n])
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for v in c.values():
        total.update(v)
    print(json.dumps(dict(totals=total,byCode=c,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
