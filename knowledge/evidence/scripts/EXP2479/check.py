from fractions import Fraction as F
from itertools import product
from math import copysign, inf, isfinite, isqrt, nextafter
from pathlib import Path
from collections import Counter
import json
import lzma
import struct
import sys

S=Path(sys.argv[1])
def load(e,n):
    p=S/f'EXP{e}'/n
    return json.loads(lzma.decompress(p.read_bytes()) if n.endswith('.xz') else p.read_bytes())
def dot(a,b):
    return sum(x*y for x,y in zip(a,b))
def cross(a,b):
    x,y,z=a; u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u
def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))
def scale(a,b):
    return tuple(x*b for x in a)
def square(a):
    return dot(a,a)
def linear(box,a):
    v=[sorted((t*x,t*y)) for (x,y),t in zip(box,a)]
    return sum(x for x,_ in v),sum(y for _,y in v)
def cells(v):
    x=F(v)
    lo=(x+F(nextafter(v,-inf)))/2
    hi=(x+F(nextafter(v,inf)))/2
    return (lo,min(hi,x)) if v==0 and copysign(1,v)<0 else (max(lo,x),hi) if v==0 else (lo,hi)
def by_positive(interval,bounds):
    assert bounds[0]>0
    v=[a/b for a,b in product(interval,bounds)]
    return min(v),max(v)
def sqrt_bounds(q,bits):
    den=1<<bits
    x=isqrt(q.numerator*den*den//q.denominator)
    return F(x,den),F(x+1,den)
def overlaps(x,y):
    return x[0]<=y[1] and y[0]<=x[1]
def quartile(a,b):
    return -1 if a<0 and b<0 else 1 if a>0 and b>0 else 0
def zero(I):
    return quartile(*I)
def decoded(b):
    return struct.unpack('>'+'d'*(len(b)//8),b)
def usable(b):
    x=decoded(b)[0]
    return isfinite(x) and x!=0 and b!=bytes.fromhex('c2bc928f996e0000')
def raw(n):
    return bytes.fromhex(n['word'])
def vec(s,k):
    return tuple(map(F,s[k]))
def cylinder(p,B,A,r):
    def poly(q):return square(cross(A,q))-r*r*square(A)
    g=scale(sub(scale(p,square(A)),scale(A,dot(p,A))),2)
    lower=poly(p)+linear(tuple((x-y,z-y) for (x,z),y in zip(B,p)),g)[0]
    upper=max(map(poly,product(*B)))
    assert lower<=poly(p)<=upper
    return zero((lower,upper)),poly(p)==0

assert cylinder((F(1),F(0),F(0)),((F(1),F(1)),(F(0),F(0)),(F(0),F(0))),(0,0,3),F(1))==(0,True)
assert cylinder((F(2),F(0),F(0)),((F(2),F(2)),(F(0),F(0)),(F(0),F(0))),(0,0,-3),F(1))==(1,False)
assert cylinder((F(0),F(0),F(0)),((F(0),F(0)),(F(0),F(0)),(F(0),F(0))),(0,0,3),F(1))==(-1,False)
[f]=json.load(sys.stdin)
scope=[f[k] for k in ['h','stream','frame','expandedDigest','streamDigest']]
earlier=load(1867,'proof.json')
assert earlier['scope']==scope
manifest=next(r for r in load(1689,'proof.json.xz')['frames'] if [r[k] for k in ['h','stream','frame','expandedDigest','streamDigest']]==scope)
remaining=load(2101,'proof.json.xz')
assert remaining['remainingBytes']==70816
prior={(r['curve']):r for r in manifest['records']}
data={r['index']:r for r in f['data']}
refs=dict(f['charts'])
rows=[]; total=Counter()
for z in f['C']:
    identifier=z['index']; m=prior[identifier]
    assert m['uvType']==4 and m['extraTupleCount']==1
    c=z['chart']; t=z['limits'][1]; d=data[m['data']]
    assert d['refs']==[['INTERSECTION',identifier,'intersection_data']]
    assert refs[c['index']]==[['INTERSECTION',identifier,'chart']]
    assert m['chart']==c['index'] and t['type']=='T' and t['n']==2
    assert m['surfaceOrder']==[[s['index'],s['kind']] for s in z['surfaces']]
    chart=raw(c['position']); T=raw(t['position'])
    assert len(T)==48 and len(chart)==24*m['sampleCount']
    assert [i for i in range(0,len(chart),24) if chart[i:i+24]==T[24:]]==[len(chart)-24]
    assert not any(chart[i:i+24]==T[:24] for i in range(0,len(chart),24))
    D=raw(d['values']); a,end=m['dataRange']
    assert [a,end]==[d['values']['at'],d['values']['end']]
    assert len(D)==end-a==32*(m['sampleCount']+1)
    assert any(r[0]<=end-32 and end<=r[1] and r[4]==identifier for v in remaining['scope']
               if v[:3]==scope[:3] for r in v[-1])
    for n in (2278,2282):
        q=load(n,'ledger.json')
        assert all(v[:3]!=scope[:3] for v in q['delta'])
    out=[]
    for slot,s in enumerate(z['surfaces']):
        kind=s['kind']; v=s['values']
        if kind not in ('CYLINDER','PLANE'):
            total['previousTorus' if kind=='TORUS' else 'blendWithheld']+=1
            continue
        O=vec(v,'pvec'); A=vec(v,'axis' if kind=='CYLINDER' else 'normal')
        X=vec(v,'x_axis'); Y=cross(A,X)
        assert min(square(A),square(X),square(Y))>0 and (square(A)!=1 or square(X)!=1 or dot(A,X)!=0)
        for j in range(2):
            xyz=decoded(T[j*24:j*24+24]); P=sub(tuple(map(F,xyz)),O)
            B=tuple((l-o,u-o) for (l,u),o in zip(map(cells,xyz),O))
            if kind=='CYLINDER':
                r=F(v['radius']); assert r>0
                exclusion,exact=cylinder(P,B,A,r)
                assert cylinder(P,B,scale(A,-1),r)==(exclusion,exact)
                dual=cross(X,Y); assert dot(A,dual)>0
                p=linear(B,A)
                intervals=[
                    ('axisDot',1,p),
                    ('unitAxisDot',1,by_positive(p,sqrt_bounds(square(A),250))),
                    ('axisLineCoefficient',1,by_positive(p,(square(A),)*2)),
                    ('rawAffineAxisCoefficient',1,by_positive(linear(B,dual),(dot(A,dual),)*2))]
            else:
                exclusion=zero(linear(B,A));exact=dot(P,A)==0
                X0=sub(X,scale(A,dot(X,A)/square(A)))
                intervals=[(name,k,by_positive(linear(B,b),den)) for k,(rawaxis,projected) in enumerate(((X,X0),(Y,Y)))
                           for name,b,den in [('rawAffine',rawaxis,(square(rawaxis),)*2),
                                              ('projectedAffine',projected,(square(projected),)*2),
                                              ('projectedUnit',projected,sqrt_bounds(square(projected),250))]]
            counts=Counter(); hits=[]
            for name,k,I in intervals:
                p=len(D)-32+8*(2*slot+k)
                for col in range(4):
                    for shift in (0,-4,-2,2,4):
                        start=len(D)-32+8*col+shift
                        if not 0<=start<=len(D)-8:continue
                        w=D[start:start+8]
                        if not usable(w):continue
                        other='ordered' if start==p and col==2*slot+k and shift==0 else 'shifted' if shift else 'otherColumn'
                        for sign in (-1,1):
                            mode=other if sign==1 else 'oppositeSign.'+other
                            counts[mode]+=1
                            r0=I if sign==1 else (-I[1],-I[0])
                            if overlaps(r0,cells(decoded(w)[0])):
                                hits.append([name,k,col,shift,sign])
            out.append(dict(slot=slot,kind=kind,T=j,exactCarrier=exact,carrierExclusion=exclusion,
                            trials=counts,hits=hits))
            total.update(counts)
            total['strictCarrierExclusions']+=bool(exclusion)
            total['exactCarrierUses']+=exact
            total['orderedOverlaps']+=sum(col==2*slot+k and shift==0 and sign==1 for _,k,col,shift,sign in hits)
    rows.append([identifier,m['data'],t['index'],[end-32,end],out])
assert len(rows)==6
print(json.dumps(dict(scope=scope,rows=rows,total=total),sort_keys=True,separators=(',',':')))
