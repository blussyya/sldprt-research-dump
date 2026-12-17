"""EXP-234. Read the ordered standard model views and their rotations."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP225'))
from placements import inputs, string, declare

VIEW=declare('moView_c')
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
AXES=((0,0,1),(0,0,-1),(-1,0,0),(1,0,0),(0,1,0),(0,-1,0))
ISO=(1/math.sqrt(3),)*3


def width(code):
    if code==629:
        return 74
    if code<=1950:
        return 82
    if code<=6000:
        return 90
    if code<10000:
        return 98
    if code<15000:
        return 118
    return 122


def read(b,a,code):
    p=a+len(VIEW)
    ref=None
    for i in range(10):
        start=p
        if i==0:
            start=a
        else:
            v=struct.unpack_from('<H',b,p)[0]
            if ref is None:
                ref=v
            assert v==ref and 0x8000<=v<0xffff, f'class reference {i}'
            p+=2
        cname=p
        x,name=string(b,p)
        assert name.startswith('*') and name.isprintable(), f'name {i}'
        flag=b[x]
        assert flag in (0,1), f'rotation flag {i}'
        q=x+1+72*flag
        R=struct.unpack_from('<9d',b,x+1) if flag else I
        assert all(math.isfinite(v) for v in R),f'finite coefficients {i}'
        for row in range(3):
            for col in range(3):
                assert abs(sum(R[3*row+k]*R[3*col+k] for k in range(3))-(row==col))<=1e-12
        p=q+width(code)-1
        assert p<=len(b)
        t=struct.unpack_from('<3d',b,q)
        assert all(math.isfinite(v) for v in t)
        first,second=[struct.unpack_from('<d',b,q+n)[0] for n in (24,58)]
        assert first==second==1
        yield start,cname,x,q,p,flag,R,t


def main(root,maps,dest):
    seen=set()
    by=defaultdict(Counter)
    tails=Counter()
    total=Counter()
    errors=[]
    out=[]
    failures=[]
    max_iso=0.
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        for s in f['streams']:
            k=s['type']
            if k not in ('Config-N','Definition'):
                continue
            b,i=s['data'],s['id']
            a=b.find(VIEW)
            if a<0:
                continue
            assert b.count(VIEW)==1
            T=by[code]
            try:
                records=list(read(b,a,code))
            except (AssertionError,struct.error,IndexError,ValueError) as err:
                failures.append([d[:8],i,code,a,str(err)])
                continue
            T['groups']+=1
            T['records']+=len(records)
            T['withRotation']+=sum(q[5] for q in records)
            tails[int.from_bytes(b[records[-1][4]:records[-1][4]+2],'little')]+=1
            for j,(p,n,x,q,z,flag,R,xyz) in enumerate(records):
                T['nonzeroVector']+=math.hypot(*xyz)>1e-12
                if 1<=j<=6:
                    want=AXES[j-1]
                    r=math.dist(R[2::3],want)
                    T['axisChecked']+=1
                    T['axisColumnMatches']+=r<=1e-12
                    T['axisRowMatches']+=math.dist(R[6:9],want)<=1e-12
                    if r>1e-12:
                        errors.append([d[:8],i,code,j,r])
                if j==7:
                    angle=math.acos(min(1,max(-1,sum(a*b for a,b in zip(R[2::3],ISO)))))
                    max_iso=max(angle,max_iso)
                    T['isometricOffDiagonal']+=angle>1e-6
                out.append([d,i,k,p,n,x,q,z,flag,j])
    for T in by.values():
        total.update(T)
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=total,bySaveCode=by,axisMismatches=errors,
                          maximumIsoAngleRad=max_iso,followingWords=tails,failures=failures,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
