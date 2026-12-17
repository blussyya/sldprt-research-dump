"""EXP-225. Compare reference-plane sketch placements with LWDATA matrices."""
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
for version in (183,188,191,199,210):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import inputs,u16,u32
from header_logs import declare
from manager import string
from references import tag
from source_refs import body_width

REF=declare('moCompRefPlane_c')
LW=declare('moLWPlaneNodeData_c')
XH=declare('gcXhatch_c')
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
TOL=1e-12


def close(a,b):
    return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<=TOL


def transpose(m):
    return tuple(m[j*3+i] for i in range(3) for j in range(3))


def planes(s,code):
    b=s['data']
    p=92
    assert b.startswith(XH,p)
    p,_=string(b,p+len(XH))
    p+=40 if code>=11000 else 28
    n=u16(b,p)
    p+=2
    out={}
    repeat=None
    for i in range(n):
        if i==0:
            assert b.startswith(LW,p)
            p+=len(LW)
        else:
            kind=u16(b,p)
            if repeat is None:
                repeat=kind
            assert kind==repeat and 0x8000<=kind<0xffff
            p+=2
        p,t=string(b,p)
        p,_=string(b,p)
        assert t=='moRefPlane_c'
        ident=u32(b,p)
        origin=struct.unpack_from('<3d',b,p+12)
        normal=struct.unpack_from('<3d',b,p+36)
        rot=struct.unpack_from('<9d',b,p+140)
        trans=struct.unpack_from('<3d',b,p+220)
        p,k=string(b,p+296)
        assert ident not in out
        out[ident]=(origin,normal,rot,trans)
    return out


def pose(b,q,code):
    assert u32(b,q)==2, 'component body word'
    t=q+body_width(code)
    ident,stamp,pre,kind,flag=struct.unpack_from('<IIHIB',b,t)
    assert pre==0 and kind in (2,3) and flag in (0,1), 'plane reference trailer'
    x=t+15
    mat=struct.unpack_from('<9d',b,x) if flag else I
    x+=72 if flag else 0
    xyz=struct.unpack_from('<3d',b,x)
    scale=struct.unpack_from('<d',b,x+24)[0]
    word=u32(b,x+35)
    assert scale==1 and word in (2,3,4), 'pose tail'
    assert all(math.isfinite(c) for c in (*mat,*xyz))
    err=max(abs(sum(mat[i*3+k]*mat[j*3+k] for k in range(3))-(i==j))
            for i in range(3) for j in range(3))
    assert err<=TOL, 'rotation dot products'
    return t,ident,stamp,kind,flag,mat,xyz,x,x+39,word


def main(root,maps,dest):
    visited=set()
    by_code=defaultdict(Counter)
    totals=Counter()
    rows=[]
    failures=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in visited:
            continue
        visited.add(d)
        lw={s['name'].split('-')[1]:planes(s,code) for s in f['streams']
            if s['type']=='Config-N-LWDATA'}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            a=b.find(REF)
            pps=lw.get(s['name'].split('-')[1])
            if a<0 or not pps:
                continue
            g=by_code[code]
            g['streamsWithDeclarationAndPlanes']+=1
            try:
                p0=a+len(REF)
                q,c=tag(b,p0,len(b))
                assert c[2]=='class', 'component class declaration'
                first=pose(b,q,code)
            except (AssertionError,IndexError,struct.error,UnicodeError) as e:
                failures.append([d[:8],s['id'],code,a,str(e)])
                continue
            k0=c[3]|0x8000
            marker=struct.pack('<H',k0)+b'\x02\0\0\0'
            candidates=[(a,p0,q,first)]
            distinct=set()
            for m in re.finditer(re.escape(marker),b):
                p=m.start()
                if p==p0 or p<2 or not 0x8000<=u16(b,p-2)<0xffff:
                    continue
                try:
                    vals=pose(b,p+2,code)
                except (AssertionError,IndexError,struct.error,UnicodeError):
                    continue
                candidates.append((p-2,p,p+2,vals))
                distinct.add(u16(b,p-2))
            g['sameTagOnAllRepeats']+=len(distinct)==1
            g['multipleRepeatedTags']+=len(distinct)>1
            for a0,p,q,(t,ident,stamp,kind,flag,mat,xyz,x,z,word) in candidates:
                g['poses']+=1
                g['explicitDeclarations']+=a0==a
                pp=pps.get(ident)
                if pp is None:
                    continue
                o,n,r,trans=pp
                g['compared']+=1
                hit=close(mat,r)
                equal=close(xyz,trans)
                g['matrixMatches']+=hit
                g['matrixCoefficientsEqual']+=mat==r
                g['transposeMatches']+=close(mat,transpose(r))
                g['thirdColumnMatchesNormal']+=close(mat[2::3],n)
                g['thirdRowMatchesNormal']+=close(mat[6:9],n)
                g['translationMatches']+=equal
                g['originsNonzero']+=math.hypot(*o)>TOL
                g['translationNonzero']+=math.hypot(*xyz)>TOL
                g['rotationOmitted']+=flag==0
                if ident+1 in pps:
                    g['shiftedPlaneIdCompared']+=1
                    g['shiftedPlaneIdMatch']+=close(mat,pps[ident+1][2])
                if hit and equal:
                    rows.append([d,s['id'],a0,p,q,t,x,z,ident,kind,flag,word])
    for g in by_code.values():
        totals.update(g)
    data=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=totals,bySaveCode=by_code,failures=failures,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
