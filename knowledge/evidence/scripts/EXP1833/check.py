"""Prove or refute straight literal parameter families on fourteen cubic grids."""
from fractions import Fraction as Q
import json
import lzma
from pathlib import Path
import sys

s=Path(sys.argv[1]); text=(s/'EXP1745/check.py').read_text()
prefix,anchor,_=text.partition('\nprior=')
assert anchor
ns={}
exec(compile(prefix,'EXP1745/check.py','exec'),ns)
base=json.loads(lzma.open(s/'EXP1776/proof.ndjson.xz').readline())
old=json.load(open(s/'EXP1809/original.json'))
raws=json.load(sys.stdin)
assert len(raws)==len(base)==289
checks=[]
forms=[]
def span_values(knots,p,n):
    return [(i,knots[i],knots[i+1]) for i in range(p,n) if knots[i]<knots[i+1]]

def build(grid):
    axes=[]
    for p,n,periodic,k,m in grid['axis']:
        assert p==3 and not periodic
        K=tuple(Q(q) for q,r in zip(k,m) for _ in range(r))
        assert len(K)==p+n+1
        b=(K[p],K[n]);axes.append((p,n,K,b,b))
    words=bytes.fromhex(grid['ctl'])
    coords=tuple(ns['num'](words[i:i+8]) for i in range(0,len(words),8))
    d=grid['dim']
    local=[coords[i:i+d]+((),(Q(1),))[not grid['rat']] for i in range(0,len(coords),d)]
    assert len(local)==axes[0][1]*axes[1][1] and all(len(x)==4 and x[3]>0 for x in local)
    return axes,local

def weights(a,t):
    r=ns['boor_coeff'](a,t);assert r==ns['independent_basis'](a,t)
    assert sum(r[1])==1 and all(x>=0 for x in r[1])
    return r

def rank_witness(points):
    piv=[]
    for identifier,row in points:
        v=list(row)
        for k,p,_ in piv:
            if v[k]:
                q=v[k]/p[k];v=[x-q*y for x,y in zip(v,p)]
        i=next((j for j,x in enumerate(v) if x),None)
        if i is not None:
            piv.append((i,v,identifier))
            if len(piv)==3:return [a[2] for a in piv]
    return None

def check(grid,i):
    axes,controls=build(grid); j=1-i
    varying, fixed=axes[i],axes[j]
    pv,nv,Kv,_,_=varying
    pf,nf,Kf,_,_=fixed
    wy=[]; fixed_tests=[]
    for cell,a,b in span_values(Kv,pv,nv):
        for k in range(1,pv+2):
            wy.append(([cell,k],weights(varying,a+(b-a)*Q(k,pv+2))))
    for k,t in enumerate(sorted(set(Kv[pv:nv+1]))):wy.append((['knot',k],weights(varying,t)))
    for cell,a,b in span_values(Kf,pf,nf):
        for k in (5,1,2,3,4,6,7,8,9,10):
            fixed_tests.append(([cell,k],a+(b-a)*Q(k,11)))
    for k,t in enumerate(sorted(set(Kf[pf:nf+1]))):fixed_tests.append((['knot',k],t))
    count=0
    for label,t in fixed_tests:
        st,W=weights(fixed,t)
        strip=[tuple(sum(w*controls[(v*axes[1][1]+u) if i==0 else (u*axes[1][1]+v)][c]
                         for u,w in enumerate(W,st)) for c in range(4)) for v in range(nv)]
        def pts():
            for name,(v,V) in wy:
                yield name,tuple(sum(w*strip[u][k] for u,w in enumerate(V,v)) for k in range(4))
        points=list(pts());assert all(q[3]>0 for _,q in points)
        count+=1
        bad=rank_witness(points)
        if bad:
            rows=dict((tuple(a),b) for a,b in points)
            assert rank_witness([(a,rows[tuple(a)]) for a in bad])
            xyz=[tuple(x/q[3] for x in q[:3]) for q in (rows[tuple(a)] for a in bad)]
            d,e=[tuple(x-y for x,y in zip(q,xyz[0])) for q in xyz[1:]]
            cross=[d[(k+1)%3]*e[(k+2)%3]-d[(k+2)%3]*e[(k+1)%3] for k in range(3)]
            assert sum(x*x for x in cross)>0

            return dict(axis='UV'[i],literalFamilyStraight=False,fixedSample=label,rank3VaryingSamples=bad,
                        checkedFixedParameters=count,varyingSamples=len(wy))
    return dict(axis='UV'[i],literalFamilyStraight=True,checkedFixedParameters=count,varyingSamples=len(wy),
                degreeBoundForMinor=3*pf)
for a,b in zip(raws,base,strict=True):
    code=a.pop('codes'); assert a==b
    after=[]
    for c in code:
        grid=c.pop('grid')
        if grid is not None:
            assert c['form'][1]==9
            checks.append([a['h'],a['stream'],a['frame'],c['nurbs'],[check(grid,i) for i in (0,1)]])
        after.append(c)
    if after:forms.append([a['h'],a['stream'],a['frame'],a['expandedDigest'],after])
assert forms==old and len(checks)==14
print(json.dumps(checks,sort_keys=True,separators=(',',':')))
