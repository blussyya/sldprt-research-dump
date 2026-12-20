"""Find the global closest point of the selected continuous saddle graph."""
from fractions import Fraction as F
import heapq
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from check import as_vec,as_float_word
from neighbourhood import I,interval,sqrt_bounds

H='bc6cecd643656164bbb38b2fd81a227d2b113d729044e243a0e6596bcfbd8aa6'
IDS={1293,1453,1456}


def square(x):
    a,b=x.lo*x.lo,x.hi*x.hi
    return I(min(a,b)if x.nonzero() else F(0),max(a,b))


def run(r,precision):
    st=r['stored']
    C,=[u for u in st['supports']if u['type']=='CYLINDER']
    T,=[u for u in st['supports']if u['type']=='TORUS']
    c,A,rr=as_vec(C['p']),as_vec(C['a']),as_float_word(C['r'])
    o,B,R=as_vec(T['p']),as_vec(T['a']),as_float_word(T['R'])
    assert abs(A[0])==1 and A[1:]==(0,0) and B==(0,0,1)
    assert c[2]==o[2] and o[:2]==(0,0) and R>rr==as_float_word(T['r'])>0
    assert st['curveSense']=='+' and st['edgeSense'] and st['start'][0]=='L' and st['end'][0]=='T'
    assert all(u['sense']=='+'for u in st['supports'])
    sig=-1 if st['supports'][0]['type']=='CYLINDER' else 1
    assert sig=={1293:-1,1453:-1,1456:1}[r['edge']]
    ys=c[1]
    origin=R*R-ys*ys;k=2*(sig*R-ys)
    verts=[as_vec(x[0])for x in st['vertices']]
    ends=sorted([v[1]-ys for v in verts])
    assert ends[0]<ends[1] and 0 in ends and all(R+sig*t>0 for t in ends)


    def box(a,b,V):
        t=I(a,b)
        sx=sqrt_bounds(interval(origin)+t*k,precision)
        sz=sqrt_bounds(interval(rr*rr)-square(t),precision)
        assert sx.lo>0 and sz.lo>0
        dx,dy,dz=-sx-V[0],t+(ys-V[1]),interval(o[2])-sz-V[2]
        return square(dx)+square(dy)+square(dz)

    def check_vertex(V):
        v0=V[1]-ys
        same=box(v0,v0,V)
        assert same.lo>0
        near=sqrt_bounds(same,precision)
        a,b=max(ends[0],v0-near.hi),min(ends[1],v0+near.hi)
        search=[str(a),str(b)]
        assert a<b and a<=v0<=b
        # |delta-delta_V| exceeds the same-y witness outside this search range.
        best,j=same.hi,v0
        queued=[(box(a,b,V).lo,a,b)]
        processed=0
        target=max(F(1,10**40),near.lo/10**6)
        while queued and processed<24000:
            h,lo,hi=heapq.heappop(queued)
            if h>=best:
                continue
            L=sqrt_bounds(h,precision).lo
            U=sqrt_bounds(best,precision).hi
            if L>0 and U-L<=target:
                heapq.heappush(queued,(h,lo,hi))
                break
            m=(lo+hi)/2
            w=box(m,m,V).hi
            if w<best:
                best,j=w,m
            for x,y in ((lo,m),(m,hi)):
                hnew=box(x,y,V).lo
                if hnew<best:
                    heapq.heappush(queued,(hnew,x,y))
            processed+=1
        low=queued[0][0]if queued else best
        v=sqrt_bounds(I(low,best),precision)
        assert low>0 and v.hi-v.lo<=target
        return dict(localizedSearchInterval=search,sourceNearestMetres=list(map(str,(v.lo,v.hi))),
                    sameYMetres=list(map(str,(near.lo,near.hi))),bisections=processed,witnessParameter=str(j))

    return dict(h=r['h'],edge=r['edge'],code=r['code'],sigma=sig,finiteRangeLower=str(ends[0]),finiteRangeUpper=str(ends[1]),
                vertices=[check_vertex(v)for v in verts])


r=[r for r in map(json.loads,sys.stdin)if r['h']==H and r['edge']in IDS]
assert len(r)==len(IDS)
p=int(sys.argv[2]);assert p>=75
print(json.dumps([run(r,p)for r in sorted(r,key=lambda r:r['edge'])],sort_keys=True,separators=(',',':')))
