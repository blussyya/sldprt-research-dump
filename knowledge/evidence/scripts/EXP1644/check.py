"""Bound the same-parameter distance from exact saddle graphs to chart chords."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import struct
import sys

S,RAW,PWORDS,N=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4])
assert N>0
sys.path.insert(0,str((S/'EXP1628').resolve()))
from neighbourhood import I, interval, sqrt_bounds

def f(s): return F(struct.unpack('<d',bytes.fromhex(s))[0])
def V(s): return tuple(map(f,s))
def sq(v):
    data=(v.lo*v.lo,v.hi*v.hi)
    return I(min(data)if v.nonzero() else F(0),max(data))
def mag(rows):return sqrt_bounds(sum((sq(x)for x in rows),start=interval(0)),85)
def out(a):return [str(a.lo),str(a.hi)]

precision={q['edge']:q for q in json.loads(PWORDS.read_text())}
def case(row):
    st=row['stored']
    c,=[s for s in st['supports']if s['type']=='CYLINDER']
    t,=[s for s in st['supports']if s['type']=='TORUS']
    C,A,r=V(c['p']),V(c['a']),f(c['r'])
    O,B,R=V(t['p']),V(t['a']),f(t['R'])
    assert [abs(A[0]),*A[1:]]==[1,0,0] and B==(0,0,1)
    assert C[2]==O[2] and O[:2]==(0,0) and R>r==f(t['r'])>0
    assert st['start'][0]=='L' and st['end'][0]=='T' and st['curveSense']=='+' and st['edgeSense']
    assert all(s['sense']=='+' for s in st['supports'])
    sig=-1 if st['supports'][0]['type']=='CYLINDER' else 1
    assert sig=={1293:-1,1453:-1,1456:1}[row['edge']]
    y0=C[1]
    a=R*R-y0*y0
    k=2*(sig*R-y0)
    d0,d1=sorted(V(v[0])[1]-y0 for v in st['vertices'])
    assert (d0==0 or d1==0) and d0<d1
    support=lambda d:(a+k*d,r*r-d*d)
    assert all(all(x>0 for x in support(d)) for d in (d0,d1))
    def point(q):
        x,z=support(q)
        return -sqrt_bounds(x,85), interval(O[2])-sqrt_bounds(z,85)
    raw=[V(v)for v in row['chart']]
    L,T=(V(st[k][1][0]) for k in ('start','end'))
    sameL=raw[0]==L
    assert L[1]==raw[0][1] and sameL
    assert T[1]==y0 and raw[-1][1]!=T[1]
    src=raw+[T]
    since=[p[1]-y0 for p in src]
    assert len(since)==len(set(since))
    assert since==sorted(since) or since==sorted(since,reverse=True)
    if since[0]>since[-1]:
        since.reverse();src.reverse()
    assert since[0]<=d0<d1<=since[-1]
    chords=list(zip(src,src[1:]))
    def dist_sq(q,ch):
        u,v=ch
        d=tuple(y-x for x,y in zip(u,v))
        w=tuple(x-y for x,y in zip(q,u))
        h=sum(x*x for x in d)
        assert h>0
        t=max(F(0),min(F(1),sum(x*y for x,y in zip(w,d))/h))
        return sum((x-t*y)**2 for x,y in zip(w,d))
    def centre(q):
        return tuple((x.lo+x.hi)/2 for x in q)
    def ranges(q):
        X,Z=point(q)
        return X,interval(y0+q),Z
    def nearest_lower(q):
        rs=ranges(q); mid=centre(rs)
        v=sqrt_bounds(min(dist_sq(mid,ch)for ch in chords),85).lo
        err=mag([interval((x.hi-x.lo)/2) for x in rs]).hi
        return max(F(0),v-err)
    result=[]
    for o,(u,v) in enumerate(zip(since,since[1:])):
        spanA,spanB=max(d0,u),min(d1,v)
        if spanA>=spanB:continue
        c0,c1=src[o],src[o+1]
        def err(q):
            y=(q-u)/(v-u)
            x,z=point(q)
            dx=x-(c0[0]+y*(c1[0]-c0[0]))
            dz=z-(c0[2]+y*(c1[2]-c0[2]))
            return mag([dx,dz])
        lo=F(0);hi=F(0);arg=None;ngl=F(0);ngu=F(0);ngarg=None
        for i in range(N):
            l=spanA+(spanB-spanA)*F(i,N);h=spanA+(spanB-spanA)*F(i+1,N)
            sl,sh=support(l),support(h)
            xmin=min(sl[0],sh[0]);zmin=min(sl[1],sh[1])
            assert xmin>0 and zmin>0
            xi=sqrt_bounds(xmin,85).lo;zi=sqrt_bounds(zmin,85).lo
            hess=mag([interval(k*k/(4*xi**3)),interval(r*r/zi**3)]).hi
            v0,v1=err(l),err(h)
            q0,q1=ranges(l),ranges(h)
            box=tuple(I(min(x.lo,y.lo),max(x.hi,y.hi))for x,y in zip(q0,q1))
            t0=(l-u)/(v-u);t1=(h-u)/(v-u)
            C0=[x+t0*(y-x)for x,y in zip(c0,c1)]
            C1=[x+t1*(y-x)for x,y in zip(c0,c1)]
            capsule=mag([x-I(min(a,b),max(a,b)) for x,a,b in zip(box,C0,C1)]).hi
            cap=min(capsule,max(v0.hi,v1.hi)+hess*(h-l)**2/8)
            if cap>hi:hi=cap
            mid=centre(box)
            safe_chord=min(chords,key=lambda ch:dist_sq(mid,ch))
            # Distance to one finite segment is convex. Its maximum over this box
            # is bounded by the maximum of its eight corner distances.
            capg=sqrt_bounds(max(dist_sq(p,safe_chord) for p in product(*[(x.lo,x.hi)for x in box])),85).hi
            if capg>ngu:ngu=capg
            for param in (l,h):
                b0=nearest_lower(param)
                if b0>ngl:ngl,ngarg=b0,param
            for bound,param in ((v0.lo,l),(v1.lo,h)):
                if bound>lo:lo,arg=bound,param
        assert 0<lo<=hi
        result.append(dict(chartSegment=o,range=list(map(str,(spanA,spanB))),subdivisions=N,
                           flag='includes appended stored T' if T in (c0,c1) else 'adjacent saved chart rows',
                           upperGapMetres=str(hi),witnessDelta=str(arg),lowerGapMetres=str(lo),
                           nearestUpperMetres=str(ngu),nearestLowerMetres=str(ngl),
                           nearestWitnessDelta=None if ngarg is None else str(ngarg)))
    assert result[0]['range'][0]==str(d0) and result[-1]['range'][1]==str(d1)
    assert all(x['range'][1]==y['range'][0] for x,y in zip(result,result[1:]))
    mx=(max(F(q['lowerGapMetres'])for q in result),max(F(q['upperGapMetres'])for q in result))
    gm=(max(F(q['nearestLowerMetres'])for q in result),max(F(q['nearestUpperMetres'])for q in result))
    assert 0<gm[0]<=gm[1] and gm[0]<=mx[1]
    saved=precision[row['edge']]
    assert saved['h']==row['h'] and saved['byteOrder']=='be'
    k0,=saved['fields']['chartChordal']
    threshold=F(struct.unpack('>d',bytes.fromhex(k0['word']))[0])
    return dict(h=row['h'],code=row['code'],edge=row['edge'],sameYMaxMetres=list(map(str,mx)),
                excludesLeadingChartY=since[0]<d0,excludesTrailingChartY=since[-1]>d1,
                savedChartChordalWord=k0['word'],savedChartChordalRaw=str(threshold),
                sameYLowerExceedsRawWord=mx[0]>threshold,sameYUpperBelowRawWord=mx[1]<threshold,
                nearestDirectedMaxMetres=list(map(str,gm)),
                nearestLowerExceedsRawWord=gm[0]>threshold,nearestUpperBelowRawWord=gm[1]<threshold,
                spans=result)
rows=[case(row)for row in map(json.loads,RAW.open())]
assert len(rows)==3
print(json.dumps(sorted(rows,key=lambda r:r['edge']),sort_keys=True,separators=(',',':')))
