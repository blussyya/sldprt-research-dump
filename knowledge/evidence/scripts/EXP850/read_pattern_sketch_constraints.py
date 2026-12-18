"""EXP-850. Read a patterned sketch's checked dimension and relation lists."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (837,537,193)]
from read_versioned_split_selections import inputs,broad
from tolerance_in_sketch_lists import dim,newwalk
from relations import relation
from arrays import u16

D='7765d286'
T=1e-9


def read(f,s):
    b=s['data'];c=f['version'];i=s['id']
    assert (c,i)==(12000,8)
    x,=[r for r in broad(b,c) if r[0]==53042]
    assert x[1]==59616
    XY=[struct.unpack_from('<2d',b,q[3]+2) for q in x[2]]
    L=[struct.unpack_from('<3H',b,q[3]) for q in x[3][0]]
    assert len(XY)==26 and len(L)==20 and not x[3][1]
    fields=[]
    def add(a,z,k):
        if a<z:
            fields.append([D,i,a,z,'patternSketch.'+k])
    def ends(j):
        a,z,_=L[j]
        return XY[a],XY[z]
    def v(a,z):
        return tuple(q-p for p,q in zip(a,z))
    def dot(a,b):
        return sum(x*y for x,y in zip(a,b))
    def position(p,line):
        a,z=ends(line)
        d=v(a,z)
        t=dot(v(a,p),d)/dot(d,d)
        q=tuple(x+t*y for x,y in zip(a,d))
        return t,q
    try:
        newwalk(b,x[1]+30,c,66800)
    except AssertionError as error:
        assert str(error)=='pattern trailer'
    else:
        raise AssertionError('old trailer test unexpectedly accepted this record')
    p=x[1]+30
    dims=[]
    for n in (0,22,0,0):
        p0=p
        assert u16(b,p)==n
        p+=2
        rows=[]
        for _ in range(n):
            p,W=dim(b,p,c,'measured')
            k,lit,t,_,_,_,kind,typ,n,flag,mode,hs,tol=W
            rows.append([k,t,kind,typ,flag,[h[-1] for h in hs],tol])
        dims.append([p0,p,rows])
    assert p==62890
    assert dims[1][2][-1]==[62636,62676,None,1,0,[1,18],[62685,62687,62794,None]]
    add(62676,62684,'lastDimensionValue')
    add(62684,62685,'lastDimensionFollowingByteUnknown')
    add(62685,62687,'lastDimensionToleranceClass')
    add(62687,62794,'lastDimensionToleranceFieldsUnknown')
    add(62794,62886,'lastDimensionFooterUnknown')
    add(62886,62890,'remainingDimensionCounts')
    axisFlags=Counter();symFlags=Counter()
    groups=[]
    for ar,n in ((1,19),(2,5),(3,20)):
        a=p
        assert u16(b,p)==n
        add(p,p+2,'relationCount')
        p+=2
        rows=[]
        for j in range(n):
            q,k,off,h=relation(b,p,c,ar)
            assert off==28 and q-p==(54,106,84)[ar-1]
            flag=u16(b,p+off+6)
            assert flag in (0,1)
            roles=[t[0] for t in h]
            slots=[t[1] for t in h]
            add(p,p+off,'relationPrefixUnknown')
            add(p+off,p+off+4,'kind')
            add(p+off+4,p+off+6,'relationHeaderWordUnknown')
            add(p+off+6,p+off+8,'relationSelector')
            add(p+off+8,p+off+14,'handleHeaderUnknown')
            for g,(tag,slot,lit) in enumerate(h):
                assert lit is None and tag in (0x8283,0x828d)
                u=p+off+14+g*12
                add(u,u+2,'pointHandleClass' if tag==0x8283 else 'lineHandleClass')
                add(u+2,u+4,'pointSlot' if tag==0x8283 else 'lineSlot')
                add(u+4,u+12,'handleTailUnknown')
            add(p+off+14+len(h)*12,q,'relationFooterUnknown')
            if ar==1:
                assert roles==[0x828d] and k in (4,5)
                V=v(*ends(slots[0]));axis=1 if k==4 else 0
                res=abs(V[axis]);control=abs(V[1-axis])
                assert math.hypot(*V)>T
                axisFlags[flag,res<=T]+=1
                test=[res,control]
            elif ar==2:
                assert k in (9,12) and sorted(roles)==[0x8283,0x828d]
                point=XY[slots[roles.index(0x8283)]]
                rt,proj=position(point,slots[roles.index(0x828d)])
                test=[rt,math.dist(proj,point)]
            else:
                assert k==11 and roles==[0x8283,0x8283,0x828d]
                y,w,line=slots
                _,proj=position(XY[w],line)
                R=tuple(2*x-q for x,q in zip(proj,XY[w]))
                test=[math.dist(XY[y],(R[0],R[1]+n)) for n in (0.,.01269,-.01269,.0012,-.0012)]
                symFlags[flag,test[0]<=T]+=1
            rows.append([p,q,k,flag,roles,slots,test])
            p=q
        groups.append([a,p,ar,rows])
    assert p==66132 and b[p:p+12]==bytes.fromhex('00000200ffffffff0c000000')
    assert axisFlags=={(0,True):6,(1,True):12,(1,False):1}
    assert symFlags=={(0,True):4,(1,False):16}
    assert sum(r[-1][1]<=T for r in groups[1][3])==0
    assert sum(r[-1][-1]<=T for r in groups[2][3] if r[3]==1)==2
    assert not any(min(r[-1][1:3])<=T for r in groups[2][3])
    J=math.atan2(*reversed(v(*ends(2))))
    K=math.atan2(*reversed(v(*ends(5))))
    theta=abs(math.remainder(K-J,math.tau))
    A0=struct.unpack_from('<d',b,60549)[0]
    F=ends(5)
    d0=math.dist(F[0],position(F[0],3)[1])
    d1=math.dist(F[1],position(F[1],3)[1])
    assert abs(A0-theta)<=T and abs(d0-d1)<=T
    D0=struct.unpack_from('<d',b,60843)[0]
    assert abs(D0-d0)>T
    checks=[[60549,'angleRadians',A0,theta],[60843,'lineSeparationMetres',D0,d0]]
    return dict(file=f['sha'],stream=i,save=c,sketch=118,dimensionGroups=dims,dimensionChecks=checks,
                relations=groups,postRelationTrailerStart=p,fields=sorted(fields))


def main():
    root,maps=map(Path,sys.argv[1:3])
    f=next(o for o in inputs(root,maps) if o['sha'][:8]==D)
    s=next(s for s in f['streams'] if s['id']==8)
    print(json.dumps(read(f,s),separators=(',',':'),sort_keys=True))


if __name__=='__main__':
    main()
