"""Compare native XYZ samples with exact tensor-product spline evaluations."""
from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
import json
from math import inf, isfinite, nextafter
from functools import cache
from pathlib import Path
import lzma
import struct
import sys

def bits(r):
    a,z,text=r
    b=bytes.fromhex(text)
    assert z-a==len(b) and len(b)%8==0
    return [b[q:q+8] for q in range(0,len(b),8)]

def num(b):
    x=struct.unpack('>d',b)[0]
    return Q(x) if isfinite(x) and b!=bytes.fromhex('c2bc928f996e0000') else None

def axis(a):
    if a['periodic']:
        return 'periodicAxis',None
    d,k,n=a['degree'],a['nKnots'],a['nVerts']
    knots=list(map(num,bits(a['knots'])))
    mults=a['mults']
    if len(knots)!=k or len(mults)!=k or not 0<d<n or any(x is None for x in knots):
        return 'declaredKnotLayout',None
    if not all(0<x<=d+1 for x in mults) or not all(x<y for x,y in zip(knots,knots[1:])):
        return 'declaredKnotOrderOrMultiplicity',None
    ex=tuple(k for k,m in zip(knots,mults) for _ in range(m))
    if len(ex)!=n+d+1 or not ex[d]<ex[n]:
        return 'expandedKnotCountOrDomain',None
    orig=tuple(map(num,bits(a['original'])))
    ext=tuple(map(num,bits(a['extended'])))
    if any(x is None for x in (*orig,*ext)) or not (orig[0]<orig[1] and ext[0]<ext[1]):
        return 'unprovedStoredIntervals',None
    return None,(d,n,ex,orig,ext)

def make_shape(s):
    if 'refused' in s:
        return s['refused'],None
    axes=[]
    for a in s['axis']:
        error,ok=axis(a)
        if error:return error,None
        axes.append(ok)
    raw=list(map(num,bits(s['controls'])))
    d=s['dim']; nu,nv=(a[1] for a in axes)
    if len(raw)!=nu*nv*d or any(x is None for x in raw):
        return 'invalidControlWidthOrValue',None
    controls=tuple(tuple(raw[i:i+d])+((),(Q(1),))[not s['rational']] for i in range(0,len(raw),d))
    if not all(q[3]>0 for q in controls):
        return 'nonpositiveControlWeight',None
    return None,(tuple(axes),controls)

def locate(a,x):
    degree,n,ks,orig,ext=a
    if x is None or not (ks[degree]<=x<=ks[n] and orig[0]<=x<=orig[1] and ext[0]<=x<=ext[1]):
        return None
    i=min(n-1,bisect_right(ks,x)-1)
    if not degree<=i<n or not ks[i]<ks[i+1]:
        return None
    return i

@cache
def boor_coeff(a,x):
    p,n,k,_,_=a
    i=locate(a,x)
    if i is None:return None
    w=[[Q(j==z) for z in range(p+1)] for j in range(p+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            h=i-p+j
            den=k[i+1+j-r]-k[h]
            assert den>0
            f=(x-k[h])/den
            w[j]=[(1-f)*v+f*z for v,z in zip(w[j-1],w[j])]
    return (i-p,w[p])

def independent_basis(a,x):
    p,n,k,_,_=a
    i=locate(a,x)
    assert i is not None
    @cache
    def basis(j,d):
        if d==0:
            return Q(j==i)
        l=k[j+d]-k[j]
        r=k[j+d+1]-k[j+1]
        return ((x-k[j])*basis(j,d-1)/l if l else Q(0))+((k[j+d+1]-x)*basis(j+1,d-1)/r if r else Q(0))
    return (i-p,[basis(j,p) for j in range(i-p,i+1)])

def evaluate(s,u,v,layout='primary',alternate=False):
    axes,values=s
    n0,n1=(a[1] for a in axes)
    if alternate:bands=[independent_basis(a,x) for a,x in zip(axes,(u,v))]
    else:bands=[boor_coeff(a,x) for a,x in zip(axes,(u,v))]
    if None in bands:return None
    (i,U),(j,V)=bands
    h=[Q(0)]*4
    for a,wa in enumerate(U,i):
        if not wa:continue
        for b,wb in enumerate(V,j):
            if not wb:continue
            q=values[a*n1+b if layout=='primary' else b*n0+a]
            t=wa*wb
            for z in range(4):h[z]+=t*q[z]
    assert h[3]>0
    return tuple(q/h[3] for q in h[:3])

def direct_homogeneous(s,u,v):
    axes,controls=s
    def fit(a,x,row):
        degree,_,knots,_,_=a
        i=locate(a,x)
        assert i is not None
        live=[list(q) for q in row[i-degree:i+1]]
        for r in range(1,degree+1):
            for j in range(degree,r-1,-1):
                k=i-degree+j
                den=knots[i+1+j-r]-knots[k]
                assert den>0
                f=(x-knots[k])/den
                live[j]=[q+f*(p-q) for q,p in zip(live[j-1],live[j])]
        return live[degree]
    nv=axes[1][1]
    columns=[fit(axes[1],v,controls[i:i+nv]) for i in range(0,len(controls),nv)]
    h=fit(axes[0],u,columns)
    assert h[3]>0
    return tuple(x/h[3] for x in h[:3])


def rounded(r,raw):
    return all(struct.pack('>d',float(x))==b for x,b in zip(r,raw))

def rounding_cell(x,b):
    y=struct.unpack('>d',b)[0]
    if y==0:
        if x==0:return not b[0]&128
        if (x<0)!=bool(b[0]&128):return False
    a,z=nextafter(y,-inf),nextafter(y,inf)
    assert isfinite(a) and isfinite(z)
    cur=Q(y)
    lo=(Q(a)+cur)/2
    hi=(Q(z)+cur)/2
    even=not b[-1]&1
    return (lo<x<hi) or (even and x in (lo,hi))


def classify(q,x,raw):
    return None if q is None else 'exact' if q==x else 'rounded' if rounded(q,raw) else 'miss'

prior={(f['h'],f['stream'],f['frame']):f for f in json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))['frames']}
counts=Counter(); shape_counts=Counter(); row_reject=Counter(); controls=Counter(); evidence=[]; examined=set(); per_version={}
for f in json.load(sys.stdin):
    k=(f['h'],f['stream'],f['frame']); p=prior.pop(k)
    assert f['expandedDigest']==p['expandedDigest'] and f['streamDigest']==p['streamDigest']
    old={x['curve']:x for x in p['records']}
    layout={i:make_shape(a) for i,a in f['shapes']}
    source={i:a for i,a in f['shapes']}
    for i,(e,s) in layout.items():
        shape_counts[e or ('rational' if source[i]['rational'] else 'nonrational')]+=1
    for c in f['curves']:
        rec=old.pop(c['id']); n=c['count']
        assert rec['chart']==c['chartId'] and rec['data']==c['dataId'] and rec['surfaceOrder']==c['support']
        assert rec['positionRange']==c['chart'][:2] and rec['dataRange']==c['data'][:2] and rec['uvType']==c['kind'] and rec['sampleCount']==n
        xyz=bits(c['chart']); vals=bits(c['data'])
        assert len(xyz)==3*n
        if c['kind']==4:assert len(vals)==4*(n+rec['extraTupleCount'])
        elif c['kind']==3:assert len(vals)==2*n
        else:raise AssertionError(c['kind'])
        counts['curves']+=1
        for slot,(id,kind) in enumerate(c['support']):
            if kind!='B_SURFACE':continue
            counts['bsplineSupports']+=1
            counts['bsplineRowUses']+=n
            e,s=layout[id]
            if e:row_reject[e]+=n;continue
            if c['kind']!=4:row_reject['notFourWordsPerRow']+=n;continue
            examined.add((*k,id))
            C=per_version.setdefault(f['code'],Counter())
            C['evaluationScope']+=n
            ch=bytes.fromhex(c['data'][2])
            for j in range(n):
                raw=xyz[3*j:3*j+3]
                x=tuple(map(num,raw))
                u,v=map(num,vals[4*j+2*slot:4*j+2*slot+2])
                if any(q is None for q in x):
                    row_reject['nonfiniteXYZ']+=1
                    continue
                q=evaluate(s,u,v)
                c0=classify(q,x,raw)
                if c0 is None:
                    row_reject['UVOutsideLiteralDomain']+=1
                    continue
                counts['testedRows']+=1
                C['admitted']+=1
                counts[c0]+=1;C[c0]+=1
                if c0=='exact':
                    counts['exactAndRoundedRawBits']+=rounded(q,raw)
                if c0 in ('exact','rounded'):
                    counts['positiveRationalSupport']+=source[id]['rational']
                    counts['positiveSlot'+str(slot)]+=1
                    assert direct_homogeneous(s,u,v)==q
                    counts['sameDirectHomogeneousDeBoor']+=1
                    if rounded(q,raw):
                        assert all(rounding_cell(y,b) for y,b in zip(q,raw))
                        counts['exactRNTECellWitnesses']+=3
                    independent=evaluate(s,u,v,alternate=True)
                    assert independent==q
                    counts['sameIndependentBasis']+=1
                elif counts['basisNegativeCrossCheck']<24:
                    assert evaluate(s,u,v,alternate=True)==q
                    counts['basisNegativeCrossCheck']+=1
                other=tuple(map(num,vals[4*j+2*(1-slot):4*j+2*(1-slot)+2]))
                tests={'swapAxes':(v,u,'primary'),'otherSlot':(*other,'primary'),'otherSlotSwapAxes':(*other[::-1],'primary'),
                       'transposedControlLayout':(u,v,'transposed')}
                base=(4*j+2*slot)*8
                for d in (-8,-4,-2,2,4,8):
                    if 0<=base+d and base+d+16<=32*n:
                        vals2=ch[base+d:base+d+16]
                        tests[f'shift{d}']=(num(vals2[:8]),num(vals2[8:]),'primary')
                alt=[]; valid_controls=0
                for label,(a,b,order) in tests.items():
                    t=classify(evaluate(s,a,b,order),x,raw)
                    controls[label+':'+(t or 'outside')]+=1
                    if t is not None:valid_controls+=1
                    if t in ('exact','rounded'):alt.append([label,t])
                if c0 in ('exact','rounded'):
                    counts['positiveWithControlTie']+=bool(alt)
                    counts['positiveAllControlsOutOfDomain']+=valid_controls==0
                    counts['positiveOnlyOneControlInDomain']+=valid_controls==1
                    counts['distinctPositiveRawAxes']+=u!=v
                    start=c['data'][0]+base
                    evidence.append([*k,c['id'],c['chartId'],c['dataId'],id,slot,j,start,start+16,c0,alt,valid_controls,
                                     f['streamDigest'],f['expandedDigest']])
    assert not old
assert not prior
print(json.dumps(dict(counts=counts,shapes=shape_counts,refusedRows=row_reject,controls=controls,perVersion=per_version,
                      testedSurfaces=len(examined),rows=evidence),sort_keys=True,separators=(',',':')))
