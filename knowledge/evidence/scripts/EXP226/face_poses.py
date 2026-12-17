"""EXP-226. Resolve the signed rotation and translation of stored face planes."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,210):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import inputs,u16
from header_logs import declare

FACE=declare('moFaceRefPlnData_c')
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
EPS=1e-12  # metres or dimensionless rotation tolerance
BODY=1e-9  # metres


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def close(a,b,tol=EPS):
    return math.dist(a,b)<=tol


def pose(b,p):
    fields=struct.unpack_from('<6dB',b,p)
    origin=fields[:3]
    normal=fields[3:6]
    flag=fields[6]
    assert all(math.isfinite(v) for v in fields[:6])
    assert abs(math.hypot(*normal)-1)<=EPS and flag in (0,1)
    at=p+49
    mat=struct.unpack_from('<9d',b,at) if flag else I
    at+=72 if flag else 0
    tail=struct.unpack_from('<4dB4d',b,at)
    vector=tail[:3]
    assert all(math.isfinite(v) for v in (*mat,*tail))
    assert tail[3]==1 and tail[4] in (0,1)
    for r in range(3):
        for c in range(3):
            assert abs(dot(mat[r*3:r*3+3],mat[c*3:c*3+3])-(r==c))<=EPS
    return origin,normal,flag,mat,at,vector,at+65


def main(root,maps,native,dest):
    surfaces={(d,c):faces for d,c,_,faces in json.loads(native.read_text())}
    done=set()
    counts=defaultdict(Counter)
    combined=Counter()
    rows=[]
    failed=[]
    mismatches=[]
    maximum=0.
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in done:
            continue
        done.add(d)
        g=counts[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            planes=surfaces.get((d,s['name'].split('-')[1]),[])
            for m in re.finditer(re.escape(FACE),b):
                a,p=m.span()
                g['declarations']+=1
                try:
                    origin,normal,flag,mat,at,vector,end=pose(b,p)
                except (AssertionError,IndexError,struct.error,UnicodeError):
                    failed.append([d[:8],s['id'],a,code])
                    continue
                want=tuple(-dot(origin,mat[k::3]) for k in range(3))
                neg_without_transpose=tuple(-dot(origin,mat[k*3:k*3+3]) for k in range(3))
                maximum=max(maximum,math.dist(want,vector))
                g['recordsRead']+=1
                g['matrixPresent']+=flag
                g['normalAsColumn']+=close(normal,mat[2::3])
                g['normalAsRow']+=close(normal,mat[6:9])
                g['projectedOrigin']+=close(want,vector)
                if math.hypot(*origin)>EPS:
                    g['nonzeroOrigin']+=1
                    g['negativeOriginWithoutRotation']+=close(vector,tuple(-x for x in origin))
                    g['wrongRotationDirection']+=close(vector,neg_without_transpose)
                    g['positiveOriginWithoutRotation']+=close(vector,origin)
                if planes:
                    g['nativeCompared']+=1
                    coplanar=[pvec for pvec,axis in planes if abs(abs(dot(normal,axis))-1)<=EPS
                              and abs(dot(normal,tuple(x-y for x,y in zip(origin,pvec))))<=BODY]
                    g['nativeCoplanar']+=bool(coplanar)
                    g['nativeUniqueCoplanar']+=len(coplanar)==1
                    if not coplanar:
                        mismatches.append([d[:8],s['id'],a,len(planes)])
                rows.append([d,s['id'],a,p,at,end,flag])
    for g in counts.values():
        combined.update(g)
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=combined,bySaveCode=counts,maxTranslationError=maximum,
                          unreadable=failed,noNativeMatch=mismatches,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
