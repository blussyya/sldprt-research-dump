"""Verify the angular display origin and affine map before the counted strings."""
from collections import Counter,defaultdict
import gzip
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

EMPTY=bytes.fromhex('fffeff00')
UNIT=struct.pack('<d',1.0)
IDENTITY=struct.pack('<9d',1,0,0,0,1,0,0,0,1)
SHIFTS=(-4,-2,2,4)


def vec(b,p):
    return struct.unpack_from('<3d',b,p)


def linear(v,p,transpose=True):
    return tuple(sum(v[k*3+j if transpose else j*3+k]*p[k] for k in range(3)) for j in range(3))


def frame(b,a,z):
    if z-a not in (213,215) or z>len(b) or b[z-120:z-115]!=bytes.fromhex('0000010001') or b[z-19:z-11]!=UNIT:
        return None
    p0=z-192; at=z-115
    pts=[vec(b,p0+24*i) for i in range(3)]
    M=struct.unpack_from('<9d',b,at); t=vec(b,at+72)
    if not all(map(math.isfinite,(*M,*t,*(k for p in pts for k in p)))):
        return None
    err=max(abs(sum(M[3*i+k]*M[3*j+k]for k in range(3))-(i==j))for i in range(3)for j in range(3))
    det=M[0]*(M[4]*M[8]-M[5]*M[7])-M[1]*(M[3]*M[8]-M[5]*M[6])+M[2]*(M[3]*M[7]-M[4]*M[6])
    if err>1e-12 or abs(det-1)>1e-12:
        return None
    copies=b[p0:p0+24]==b[p0+24:p0+48]
    j=0 if copies else 2
    p=pts[j]
    apply=lambda M,t,p,transpose=True,sign=1:math.hypot(*(x+sign*y for x,y in zip(t,linear(M,p,transpose))))
    e=apply(M,t,p)
    hist=[apply(M,t,s)<=1e-9 for s in pts]
    control={
      'otherSlot':hist[2 if j==0 else 0], 'otherDuplicate':hist[1],
      'rowNoTranspose':apply(M,t,p,False)<=1e-9, 'reverseSign':apply(M,t,p,True,-1)<=1e-9,
      'originWithoutMatrix':math.hypot(*(x+y for x,y in zip(t,p)))<=1e-9,
      'oneMicronX':apply(M,t,(p[0]+1e-6,*p[1:]))<=1e-9,
      'shiftedPosition':sum(frame_shift(b,p0+24*j+s,M,t) for s in SHIFTS),
    }
    return dict(at=at,originAt=p0+24*j,pointAt=p0,copies=copies,scaleAt=z-19,orthogonality=err,
                determinantError=abs(det-1),positionResidual=e,passOrigin=e<=1e-9,
                noncardinal=any(1e-9<abs(x)<1-1e-9 for x in M),controls=control)


def frame_shift(b,p,M,t):
    v=vec(b,p)
    return all(math.isfinite(x) for x in v) and math.hypot(*(x+y for x,y in zip(t,linear(M,v))))<=1e-9


def tail(b,p,z):
    if p+228>z or b[p:p+4]!=EMPTY or b[p+10:p+14]!=b'\xff'*4 or b[p+212:p+228]!=EMPTY*4:
        return False
    if not 0x8000<=struct.unpack_from('<H',b,p+4)[0]<65535:
        return False
    return (b[p+84:p+156]==IDENTITY and b[p+188:p+196]==UNIT and b[p+204:p+212]==UNIT)


def sources(gaps,frame_paths):
    source=defaultdict(set)
    original=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    if str(gaps)!='-':
        for h,c,i,k,a,z,x,y,_ in json.load(open(gaps))['rows']:
            if k=='Config-N-ResolvedFeatures' and (x,y) in [('angularShape.f64Radians','angularShape.displayCString'),('angularShape.duplicatedF64','feature.name')]:
                source[h,i].add((a,z,0 if x.endswith('Radians') else 1))
        return source
    for path in frame_paths:
        for r in json.loads(gzip.decompress(path.read_bytes())):
            if r[-1] is None or r[0] in original:
                continue
            offs,copy=r[-1]
            source[r[0],r[1]].add((r[-2]+8 if path.name.startswith('net-literal') else r[-3]+8,offs[0],0))
            source[r[0],r[1]].add((copy+8,-1,1))
    return source


def main(root,maps,gaps,out,*paths):
    Q=sources(gaps,paths); C=Counter(); by=defaultdict(Counter); rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            b,i=s['data'],s['id']
            for a,z,kind in sorted(Q.pop((h,i),())):
                if a<0:continue
                if kind==0:
                    C['frameScopes']+=1;by[c]['frameScopes']+=1
                    r=frame(b,a,z)
                    if r is None:
                        continue
                    for d in (C,by[c]):
                        d['transforms']+=1;d['matchedOrigins']+=r['passOrigin'];d['originFirstCopy']+=r['copies'];d['noncardinal']+=r['noncardinal']
                        for k,v in r['controls'].items():d[k]+=v
                    rows.append(dict(file=h,stream=i,code=c,kind='affine',start=a,end=z,**r))
                else:
                    C['identityScopes']+=1;by[c]['identityScopes']+=1
                    z=z if z>=0 else min(a+228,len(b))
                    if not tail(b,a,z):continue
                    C['identityTails']+=1;by[c]['identityTails']+=1
                    C['identityShift']+=sum(tail(b,a+s,z+s) for s in SHIFTS)
                    rows.append(dict(file=h,stream=i,code=c,kind='tail',start=a,end=a+228))
    assert not Q
    rows.sort(key=lambda r:(r['file'],r['stream'],r['start']))
    out.write_text(json.dumps(dict(counts=C,codes=by,rows=rows),separators=(',',':'))+'\n')
    print(C);print('max position residual',max((r.get('positionResidual',0) for r in rows),default=0))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
