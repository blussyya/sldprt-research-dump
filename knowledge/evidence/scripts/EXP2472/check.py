from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import json,struct,sys

sys.path.insert(0,str(Path(sys.argv[3])/'EXP2389'))
from box import cell as reference

def val(b):
    e=(b>>52)&2047
    assert e!=2047
    m=(b&((1<<52)-1))+(1<<52 if e else 0)
    return (-1 if b>>63 else 1)*F(m)*F(2)**(e-1075 if e else -1074)

def cell(h):
    b=int(h,16);p=val(b)
    if p==0:
        w=F(2)**-1075
        c=(-w,F(0)) if b>>63 else (F(0),w)
    else:
        z= -1 if b>>63 else 1
        c=((p+val(b-z))/2,(p+val(b+z))/2)
    assert c==reference(h)
    return c

def plus(r):
    return tuple(sum(c) for c in zip(*r,strict=True))

def mul(a,b):
    p=[u*v for u in a for v in b]
    return min(p),max(p)

def sq(a):
    x,y=a
    return (0 if x<=0<=y else min(x*x,y*y)),max(x*x,y*y)

def bin2(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-int(q<F(2)**k)

def test(b,q):
    lo,hi=b
    d=max(lo-q,q-hi,0)
    return dict(intervalSigns=[sgn(lo-q),sgn(hi-q)],excludes=bool(d),gapBinaryExponent=bin2(d) if d else None)

def sgn(x):return (x>0)-(x<0)
def dot(a,b):return sum(u*v for u,v in zip(a,b,strict=True))

scope={(r['h'],r['edge'],r['fin']):r for r in json.load(open(sys.argv[2]))['rows']}
pre={(r['h'],e['edge'],t['fin']):t for r in json.load(open(sys.argv[1])) for e in r['edges'] for t in e['terms'] if t['hostType']=='PLANE'}
assert len(scope)==len(pre)==298
rows=[];C=Counter()
for r in json.load(sys.stdin):
    for e in r['edges']:
        for t in e['terms']:
            key=(r['h'],e['edge'],t['fin'])
            q=scope.pop(key)
            assert q['expandedDigest']==r['expandedDigest'] and q['parameters']==t['parameters'] and q['host']==t['host']
            D=t.pop('checkInput',None);assert t==pre.pop(key)
            if D is None:
                assert t['periodic'];C['periodic held out']+=1;continue
            _,N,X=D['rawChart']
            a=[val(int(w,16)) for w in N]
            b=[val(int(w,16)) for w in X]
            d=dot(a,b);u=dot(a,a);v=dot(b,b)
            assert sgn(d)==q['storedNormalDotReferenceSign']
            if not d and (u!=1 or v!=1):
                C['orthogonal but nonunit controls not used']+=1
                continue
            mark='raw nonorthogonal' if d else 'exact orthonormal control'
            A=list(map(cell,N));B=list(map(cell,X))
            orth=test(plus(mul(x,y) for x,y in zip(A,B,strict=True)),0)
            normN=test(plus(map(sq,A)),1);normX=test(plus(map(sq,B)),1)
            if not d:
                assert not any(t['excludes'] for t in [orth,normN,normX])
            C[mark]+=1
            for k,t0 in [('dot',orth),('normal norm',normN),('reference norm',normX)]:
                if t0['excludes']:C[k+' excludes']+=1
            hits=sum(t0['excludes'] for t0 in [orth,normN,normX])
            if d:C['at least one condition excludes' if hits else 'all necessary boxes overlap']+=1
            rows.append(dict(h=r['h'],frame=r['expandedDigest'],code=r['code'],cfg=r['cfg'],edge=e['edge'],fin=t['fin'],face=t['face'],plane=t['host'],
                             case=mark,rawSigns=[sgn(d),sgn(u-1),sgn(v-1)],dot=orth,normalNormSquared=normN,referenceNormSquared=normX))
assert not scope and not pre and C['raw nonorthogonal']==42
print(json.dumps(dict(counts=C,rows=rows),sort_keys=True,separators=(',',':')))
