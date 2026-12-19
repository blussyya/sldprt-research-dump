"""Validate complete indexed reference-plane poses against the lightweight plane."""
from bisect import bisect_right
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,225)]
from arrays import inputs
from feature_nodes import body,candidates,features_tag,xml
from placements import planes,transpose

ENDS={9000:(152,),11000:(160,),17000:(164,182)}
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
MARK=bytes.fromhex('ffff01000e00')+b'moRefPlnData_c'
BAD=(AssertionError,IndexError,KeyError,UnicodeError,struct.error,ValueError)


def dot(m,v):
    return tuple(sum(m[3*i+k]*v[k] for k in range(3)) for i in range(3))


def read_pose(b,p,z):
    if p<2 or p+81>z or b[p+48] not in (0,1):
        return None
    flag=b[p+48]
    end=p+81+72*flag
    if end>z:
        return None
    lit=b[p-len(MARK):p]==MARK
    if not (lit or 0x8000<=struct.unpack_from('<H',b,p-2)[0]<0xffff):
        return None
    pos=struct.unpack_from('<6d',b,p)
    m=struct.unpack_from('<9d',b,p+49) if flag else I
    frame=struct.unpack_from('<4d',b,p+49+72*flag)
    o,n,t,scale=pos[:3],pos[3:],frame[:3],frame[3]
    if scale!=1 or not all(math.isfinite(x) for x in (*pos,*frame,*m)):
        return None
    if abs(math.hypot(*n)-1)>1e-12:
        return None
    err=max(abs(sum(m[3*i+k]*m[3*j+k] for k in range(3))-(i==j))for i in range(3)for j in range(3))
    if err>1e-12:
        return None
    return o,n,m,t,lit,err,flag,end


def main(root,maps,gaps,out):
    original=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    wanted=defaultdict(list)
    if str(gaps)!='-':
        for h,c,i,k,a,z,x,y,_ in json.load(open(gaps))['rows']:
            if c in ENDS and k=='Config-N-ResolvedFeatures' and (x,y)==('feature.tail','feature.name'):
                wanted[h,i].append((a,z))
    result=[]; by=defaultdict(Counter); C=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if c not in ENDS or (str(gaps)=='-' and h in original):continue
        ss={s['name']:s for s in f['streams']}
        k=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        keys={(int(q.get('id')),q.get('Name')) for q in xml(k) if q.get('id') and q.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            b,i=s['data'],s['id']; q=wanted.pop((h,i),[]) if str(gaps)!='-' else None
            if q==[]:continue
            try:
                L=planes(ss[s['name'].replace('-ResolvedFeatures','-LWDATA')],c)
                N=[(a,z,j) for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in keys]
            except BAD:
                C['unreadableScope']+=1
                continue
            A=[n[0] for n in N]
            if q is None:q=[(x,y) for x,y in zip(A,A[1:])]
            D=by[c]
            for a,z in q:
                j=bisect_right(A,a)-1
                if j<0 or j+1>=len(A) or A[j+1]!=z or N[j][2] not in L:continue
                _,name,ident=N[j]
                C['indexedPlaneScopes']+=1;D['indexedPlaneScopes']+=1
                try:p,_=body(b,name,z,c)
                except BAD:p=None
                if p is None:continue
                e=p[3]
                checks=[(e+k,vals) for k in ENDS[c] if(val:=read_pose(b,e+k,z)) is not None for vals in (val,)]
                if len(checks)!=1:
                    C['noUniquePose']+=1;D['noUniquePose']+=1
                    continue
                at,(o,n,m,t,lit,err,flag,pose_end)=checks[0]; expected=L[ident]
                # Class position is not a fitting input; the preceding feature sets the owner.
                agrees=[b[at:at+48]==struct.pack('<6d',*expected[0],*expected[1]),
                        struct.pack('<12d',*m,*t)==struct.pack('<12d',*expected[2],*expected[3])]
                same=all(agrees)
                normal=math.dist(tuple(m[3*k+2]for k in range(3)),n)
                origin=math.dist(dot(transpose(m),o),tuple(-x for x in t))
                other=sum(all(math.dist(x,y)<=1e-12 for x,y in zip((o,n,m,t),q0)) for qid,q0 in L.items() if qid!=ident)
                shift=0
                for d in (-4,-2,2,4):
                    w=read_pose(b,at+d,z)
                    shift+=bool(w and all(math.dist(x,y)<=1e-12 for x,y in zip(w[:4],expected)))
                for v in (C,D):
                    v['candidatePoses']+=1;v['exactBits']+=same;v['allGeometryMatches']+=all(math.dist(x,y)<=1e-12 for x,y in zip((o,n,m,t),expected));v['literal']+=lit
                    v['normalMatches']+=normal<=1e-12;v['transformOriginMatches']+=origin<=1e-12;v['otherPlaneMatches']+=other;v['shiftHits']+=shift
                    v['poseOffset'+str(at-e)]+=1; v['flag'+str(flag)]+=1
                result.append(dict(file=h,stream=i,code=c,plane=ident,at=at,bodyEnd=e,left=a,end=z,literal=lit,flag=flag,poseEnd=pose_end,
                                   bitOriginAndNormal=agrees[0],bitRotationAndTranslation=agrees[1],
                                   orthogonality=err,normalResidual=normal,originResidual=origin,
                                   shifted=shift,competing=other))
    assert not wanted
    result.sort(key=lambda r:(r['file'],r['stream'],r['at']))
    out.write_text(json.dumps(dict(counts=C,byCode=by,rows=result),separators=(',',':'))+'\n')
    print(C);print(by)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
