"""Compare fixed trailing axis cache fields with their containing named axis objects."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}')for x in (183,203)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml

D=struct.Struct('<d')
V=struct.Struct('<3d')
H=struct.Struct('<H')
S=bytes.fromhex('ffff01001300')+b'moSurfaceAxisData_c'
assert len(S)-6==int.from_bytes(S[4:6],'little')
SHIFTS=(-4,-2,2,4)


def axis(b,p):
    a,z=V.unpack_from(b,p),V.unpack_from(b,p+24)
    n=math.dist(a,z)
    if not 1e-8<n<100 or not all(math.isfinite(x) and abs(x)<100 for x in a+z):
        return
    return (a,n,tuple((v-u)/n for u,v in zip(a,z)))


def cache(b,p):
    if b[p+88:p+104]!=struct.pack('<2d',1,-1):
        return
    a,n,u=V.unpack_from(b,p+104),D.unpack_from(b,p+80)[0],V.unpack_from(b,p+128)
    t=D.unpack_from(b,p+152)[0]
    if not 1e-8<n<100 or not all(math.isfinite(x) and abs(x)<100 for x in a+u) or abs(math.hypot(*u)-1)>1e-12:
        return
    return a,n,u,t


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def main(root,maps,census,include_geometry=False):
    original=census is not None
    W=defaultdict(list)
    if original:
        for h,c,i,_,a,z,left,right,_ in json.loads(lzma.decompress(census.read_bytes()) if census.suffix=='.xz' else census.read_text())['rows']:
            if h.startswith('118a3cb0') and z-a==164 and (left,right)==('copiedNamingLink.savedSecond','feature.name'):
                W[h,i].append((a,z))
    C=Counter(); out=[]; all_axes=[]
    for f in inputs(root,maps):
        h=f['sha'];c=f['version']
        if original and not any(k[0]==h for k in W):
            continue
        kw=next((s for s in f['streams']if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if kw is None:continue
        try:
            names={(int(e.get('id')),e.get('Name'))for e in xml(kw)if e.get('id')and e.get('Name')}
        except Exception:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            gap=W.pop((h,i),None)if original else ()
            if original and not gap or not original and S not in b:
                continue
            try:
                F=[q for q in candidates(b,features_tag(b))if q[2:]in names]
            except (AssertionError,struct.error):
                continue
            A=[q[0]for q in F]
            scoped=[]
            if original:
                L=0
                tags=Counter()
                for a,z in gap:
                    j=bisect_left(A,z)
                    if not 0<j<len(F)or A[j]!=z:
                        continue
                    p=F[j-1][0]+299
                    literal=b.startswith(S,p)
                    L+=literal
                    if not literal:
                        t=H.unpack_from(b,p)[0]
                        if not 0x8000<=t<0xffff:continue
                        tags[t]+=1
                    source=p+(len(S)if literal else 2)
                    scoped.append((a,z,j,source,literal))
                C['originalScopesWithLiteral']+=L>0
                C['originalScopesWithOneRepeatTag']+=len(tags)==1
            else:
                for m in re.finditer(re.escape(S),b):
                    j=bisect_left(A,m.start())-1
                    if not 0<=j<len(F)-1 or m.end()+48>=A[j+1]:
                        continue
                    z=A[j+1]
                    if z-164<=m.end()+48:
                        continue
                    scoped.append((z-164,z,j+1,m.end(),True))
            for a,z,j,p,lit in scoped:
                C['testedIntervals']+=1
                C['literalSources']+=lit
                C['shortSources']+=not lit
                pair=axis(b,p)
                measured=cache(b,a)
                if not pair or not measured:
                    continue
                x,L,U=pair
                y,R,V0,T=measured
                C['checkedCache']+=1
                C['startBits']+=b[p:p+24]==b[a+104:a+128]
                C['startWithin1nm']+=math.dist(x,y)<=1e-9
                C['lengthWithin1nm']+=abs(L-R)<=1e-9
                C['lengthBits']+=D.pack(L)==D.pack(R)
                C['directionWithin1e12']+=math.dist(U,V0)<=1e-12
                C['tailRepeatsLength']+=D.pack(T)==D.pack(R)
                C['tailRepeatsHalfLength']+=D.pack(T)==D.pack(.5*R)
                C['shiftedDirectionMatches']+=sum(math.dist(V.unpack_from(b,a+128+j),U)<=1e-12 for j in SHIFTS)
                C['shiftedStartMatches']+=sum(math.dist(V.unpack_from(b,a+104+j),x)<=1e-9 for j in SHIFTS)
                C['shiftedLengthMatches']+=sum(abs(D.unpack_from(b,a+80+j)[0]-L)<=1e-9 for j in SHIFTS)
                cache_end=tuple(t+R*v for t,v in zip(y,V0))
                g=[h[:8],i,c,F[j-1][2],F[j][2],a,p,lit,math.dist(x,y),abs(R-L),math.dist(U,V0),
                   math.dist(cache_end,tuple(t+L*v for t,v in zip(x,U)))]
                out.append((g,pair,measured))
                all_axes.append((h[:8],i,F[j-1][2],pair))
    assert not W
    results=[]
    jobs=[]
    for g,pair,val in out:
        y,D0,V0,T=val
        conf=g[1]
        owner=g[3]
        verified=[]
        if g[8]>1e-9 or g[9]>1e-9:
            for file,i,n,(x,L,U)in all_axes:
                if file==g[0] and math.dist(x,y)<=1e-9 and abs(L-D0)<=1e-9 and math.dist(U,V0)<=1e-12:
                    verified.append([i,n])
            C['mismatchedOwn']+=1
            C['otherObjectInSameConfig']+=any(a==conf and b!=owner for a,b in verified)
            C['sameObjectInOtherConfig']+=any(a!=conf and b==owner for a,b in verified)
            C['differentObjectInOtherConfig']+=any(a!=conf and b!=owner for a,b in verified)
            C['noCheckedSource']+=not verified
        r0=tuple(a-b for a,b in zip(y,pair[0]))
        axis_dist=math.hypot(*cross(r0,pair[2]))
        C['sameInfiniteAxis']+=axis_dist<=1e-9
        C['sameEndPoint']+=g[11]<=1e-9
        if g[8]>1e-9 or g[9]>1e-9:
            C['mismatchedOwnSameInfiniteAxis']+=axis_dist<=1e-9
            C['mismatchedOwnSameEndPoint']+=g[11]<=1e-9
        if include_geometry:
            jobs.append([g[0],g[1],g[2],g[3],g[5],pair[0],pair[2],y,V0,T,g[8]>1e-9 or g[9]>1e-9])
        results.append([*g,verified,axis_dist])
    print(json.dumps(dict(counts=C,rows=results,**({'privateGeometry':jobs}if include_geometry else {})),indent=1,sort_keys=True))


if __name__=='__main__':
    args=sys.argv[1:]
    p,q,*r=map(Path,[x for x in args if x!='--private-geometry'])
    main(p,q,r[0]if r else None,include_geometry='--private-geometry'in args)
