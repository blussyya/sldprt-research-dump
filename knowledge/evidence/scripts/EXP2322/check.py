from collections import Counter
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

s,p=map(Path,sys.argv[1:3])
sys.path.insert(0,str(p))
from exact import pieces, family, dot, cross2, sub, sc, sgn

words,basis,pow2=family(s)
def length_bin(q):
    if not q:
        return None
    assert q>0
    lo=pow2(q)//2
    return [lo,lo+1]

def ends(C,d):
    a,b,c=C
    return (
        sc(sub(b,a),2/d),sc(sub(c,b),2/d),
        sc(sub(sub(c,b),sub(b,a)),2/(d*d)),
    )

def direct_jets(g,direction):
    degree,n,dim,_,_,_=g['flags']
    assert degree==2 and dim==2
    knots=[x for x,m in zip(words(g['knots']),g['mult']) for _ in range(m)]
    V=list(zip(*[iter(words(g['controls']))]*dim,strict=True))
    lo,hi=sorted(words(x)[0] for x in g['params'])
    occupied=[(j,max(lo,knots[j]),min(hi,knots[j+1])) for j in range(degree,n)
              if max(lo,knots[j])<min(hi,knots[j+1])]
    def deriv(v,k,o):
        return [sc(sub(b,a),Q(o)/(k[i+o+1]-k[i+1])) if k[i+o+1]!=k[i+1] else (Q(0),Q(0))
                for i,(a,b) in enumerate(zip(v,v[1:]))]
    first=deriv(V,knots,degree)
    second=deriv(first,knots[1:-1],degree-1)
    def ev(V,k,p,j,t):
        a=basis(k,p,j,t)
        return tuple(sum(x*y for x,y in zip(a,v)) for v in zip(*V))
    out=[(ev(first,knots[1:-1],1,j-1,a),ev(first,knots[1:-1],1,j-1,b),
          ev(second,knots[2:-2],0,j-2,a)) for j,a,b in occupied]
    if direction<0:
        out=[(sc(b,-1),sc(a,-1),c) for a,b,c in out[::-1]]
    return out

def inspect(g):
    P,direction=pieces(g,s)
    lo,hi=sorted(words(x)[0] for x in g['params'])
    K=[x for x in words(g['knots']) if lo<x<hi]
    interval=[lo,*K,hi]
    widths=[b-a for a,b in zip(interval,interval[1:])]
    if direction<0:
        widths.reverse()
    assert len(P)==len(widths)==16 and all(d>0 for d in widths)
    J=[ends(C,d) for C,d in zip(P,widths)]
    assert J==direct_jets(g,direction)
    out=[]
    for i in range(len(P)):
        j=(i+1)%len(P)
        assert P[i][-1]==P[j][0]
        _,L,LL=J[i]
        R,_,RR=J[j]
        a,b=dot(L,L),dot(R,R)
        assert a>0 and b>0
        c=cross2(L,R)
        D=dot(L,R)
        t1,t2=cross2(L,LL),cross2(R,RR)
        assert any(x!=0 for x in L) and any(x!=0 for x in R)
        curv=sgn(t1)==sgn(t2) and t1*t1*b**3==t2*t2*a**3
        out.append(dict(join=i+1,seam=j==0,exactC1=L==R,exactC2=L==R and LL==RR,
                         positiveAlignedTangent=c==0 and D>0,tangentDotSign=sgn(D),
                         curvatureEqual=curv,tangentTanBin=length_bin((c/D)**2) if D else None))
    return out

baseline=json.loads((p/'proof.json').read_bytes())
selected={r['h']:r for r in baseline if r['h'].startswith('47b2b860')}
checked=[]
for row in json.load(sys.stdin)['rows']:
    if row['h'] not in selected:
        continue
    r=selected.pop(row['h'])
    assert row['cfg']==r['config']==0 and row['localDigest']==r['ordinaryLocalBodiesStreamDigest']
    for m,q in zip(row['local'],r['archive'],strict=True):
        assert m['digest']==q['frame']
        if q['certifiedArchiveIdentity'] is None:
            continue
        (face,)=m['diagnostic']['candidate']
        assert face['wholeTopo'] and face['fullRosters']
        for l in face['loops']:
            assert l['exactOwnLinks'] and l['literalNoVertices']
            joins=inspect(l['curve'])
            checked.append([row['h'],m['digest'],face['face'],l['fin'],l['trim'],l['rawDepthType'],joins])
assert not selected and len(checked)==4
counts=Counter()
for row in checked:
    for j in row[-1]:
        counts['all']+=1
        counts['seam']+=j['seam']
        for k in ('exactC1','exactC2','positiveAlignedTangent','curvatureEqual'):
            counts[k]+=j[k]
        counts['positive dot']+=j['tangentDotSign']>0
print(json.dumps(dict(counts=counts,rows=checked),sort_keys=True,separators=(',',':')))
