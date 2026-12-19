"""Read the stored sketch anchor and affine frame between indexed feature nodes."""
from bisect import bisect_right
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

TAIL=bytes.fromhex('000000000000000000000000000001')
NEG=struct.pack('<d',-1.)
UNIT=struct.pack('<d',1.)
PAT=re.compile(re.escape(TAIL))
UNIT_PATTERN=re.compile(re.escape(UNIT))
ERROR=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)


def check(b,a,z,p):
    if p-137<a or p+105>z or b[p-15:p]!=TAIL or b[p-137:p-129]!=NEG or b[p+96:p+104]!=UNIT or b[p+104]:
        return None
    anchor=struct.unpack_from('<6d',b,p-129)
    o,n=anchor[:3],anchor[3:]
    v=struct.unpack_from('<12d',b,p)
    R,t=v[:9],v[9:]
    if not all(math.isfinite(x) and abs(x)<=100 for x in (*o,*n,*R,*t)):
        return None
    err=max(abs(sum(R[3*i+k]*R[3*j+k] for k in range(3))-(i==j)) for i in range(3) for j in range(3))
    if err>1e-12 or math.dist(n,R[2::3])>1e-12:
        return None
    q=tuple(sum(R[3*j+k]*o[j] for j in range(3))+t[k] for k in range(3))
    alt=tuple(sum(R[3*k+j]*o[j] for j in range(3))+t[k] for k in range(3))
    shift=0
    for d in (-4,-2,2,4):
        shift+=math.dist(struct.unpack_from('<3d',b,p-105+d),R[2::3])<=1e-12
    return dict(normalResidual=math.dist(n,R[2::3]),planeResidual=abs(q[2]),originResidual=math.hypot(*q),
                reversedRowResidual=abs(alt[2]),orthogonality=err,shiftedNormal=shift)


def original_candidates(b,a,z):
    for m in UNIT_PATTERN.finditer(b,a+96,z):
        p=m.start()-96
        v=struct.unpack_from('<12d',b,p)
        if not all(map(math.isfinite,v)) or max(map(abs,v))>100:
            continue
        R=v[:9]
        if max(abs(sum(R[3*i+k]*R[3*j+k] for k in range(3))-(i==j))
               for i in range(3) for j in range(3))<=1e-12:
            yield p


def independent_candidates(b,a,z):
    for m in PAT.finditer(b,a,z):
        p=m.end()
        if p+105<=z and b[p+96:p+104]==UNIT:
            yield p


def main(fixtures,maps,source,out):
    original=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    held_out=str(source)=='-'
    needed=defaultdict(list)
    if not held_out:
        for h,i,a,z in json.loads(lzma.decompress(source.read_bytes())):
            needed[h,i].append((a,z))
    result=[]
    C=Counter()
    by=defaultdict(Counter)
    seen=set()
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        if h in seen or (held_out and h in original):
            continue
        seen.add(h)
        s0=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        ids={(int(q.get('id')),q.get('Name')):q.tag for q in xml(s0) if q.get('id') and q.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            bounded=needed.pop((h,i),[])
            if not held_out and not bounded:
                continue
            try:
                N=[(a,z,j,ids[j,n]) for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in ids]
            except ERROR:
                C['unreadableIndex']+=1
                continue
            if held_out:
                scope=((max(lo,hi-1300),hi,j,k,kind,independent_candidates)
                       for (_,lo,j,kind),(hi,_,k,_) in zip(N,N[1:]) if kind=='Sketch')
            else:
                A=[n[0] for n in N]
                scope=[]
                for a,z in bounded:
                    j=bisect_right(A,a)-1
                    C['originalGap']+=1
                    if j<0 or j+1>=len(N) or z>N[j+1][0]:
                        continue
                    scope.append((a,z,N[j][2],N[j+1][2],N[j][3],original_candidates))
            B=by[c]
            for a,z,owner,after,kind,find in scope:
                for p in find(b,a,z):
                    C['boundedCandidates']+=1
                    B['boundedCandidates']+=1
                    data=check(b,a,z,p)
                    if data is None or kind!='Sketch':
                        continue
                    for D in (C,B):
                        D['matchedFrame']+=1
                        D['coplanarAnchor']+=data['planeResidual']<=1e-9
                        D['isAffineOrigin']+=data['originResidual']<=1e-9
                        D['rotatedRowAnchor']+=data['reversedRowResidual']<=1e-9
                        D['shiftedNormal']+=data['shiftedNormal']
                    result.append(dict(file=h,stream=i,code=c,left=a,end=z,owner=owner,next=after,at=p,**data))
    assert not needed
    result.sort(key=lambda r:(r['file'],r['stream'],r['at']))
    out.write_text(json.dumps(dict(counts=C,byCode=by,rows=result),sort_keys=True,separators=(',',':'))+'\n')
    print(C)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
