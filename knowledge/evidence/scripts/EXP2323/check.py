from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from math import inf,nextafter
from pathlib import Path
from struct import unpack
import sys

s,p,q=map(Path,sys.argv[1:4])
sys.path.insert(0,str(p))
from exact import pieces,family,dot,cross2,sub
words,_,pow2=family(s)

def cell(t):
    x=Q(t)
    return ((x+Q(nextafter(t,-inf)))/2,(x+Q(nextafter(t,inf)))/2)

def turn(a,b,c):
    return cross2(sub(b,a),sub(c,b))

def fixed_neighbors(a,c,box):
    t0,t1=Q(0),Q(1)
    for x,y,ab in zip(a,c,box):
        d=y-x
        if not d:
            if not ab[0]<x<ab[1]:
                return False
            continue
        u,v=sorted((e-x)/d for e in ab)
        t0=max(t0,u)
        t1=min(t1,v)
    return t0<t1 and t1>0 and t0<1

def test(g,prior):
    S,direction=pieces(g,s)
    degree,n,dim,_,_,_=g['flags']
    assert degree==2 and dim==2
    knots=[x for x,m in zip(words(g['knots']),g['mult']) for _ in range(m)]
    X=bytes.fromhex(g['controls'][2])
    values=list(zip(*[iter(unpack('>'+len(X)//8*'d',X))]*dim,strict=True))
    lo,hi=sorted(words(x)[0] for x in g['params'])
    j=[j for j in range(degree,n) if max(lo,knots[j])<min(hi,knots[j+1])]
    controls=[(k-2,k-1,k) for k in j]
    if direction<0:
        controls=[c[::-1] for c in controls[::-1]]
    assert len(S)==len(controls)==16
    result=[]
    anchors=set();handles=set()
    for i,(l,r) in enumerate(zip(controls,controls[1:])):
        if any(tuple(map(Q,values[k]))!=a for k,a in zip(l+r,S[i]+S[i+1])) or l[-1]!=r[0]:
            result.append([i+1,'not one shared stored-control join'])
            continue
        ident=l[1],l[2],r[1]
        assert len(set(ident))==3 and ident[1] not in anchors
        anchors.add(ident[1]); handles.update((ident[0],ident[2]))
        a,b,c=(tuple(map(Q,values[t])) for t in ident)
        v=turn(a,b,c); d=dot(sub(b,a),sub(c,b))
        assert v and d>0
        k=pow2((v/d)**2)//2
        assert prior[i]['tangentTanBin']==[k,k+1]
        box=[cell(x) for t in ident for x in values[t]]
        extreme=[turn(d[:2],d[2:4],d[4:]) for d in product(*box)]
        assert len(extreme)==64 and min(extreme)<=v<=max(extreme)
        a0=a
        a,b=min(extreme),max(extreme)
        rem=a if a>0 else -b if b<0 else Q(0)
        k=pow2(rem)
        result.append([i+1,list(ident),('cells exclude collinearity' if rem else 'cells admit collinearity'),
                       None if k is None else [k,k+1],fixed_neighbors(a0,c,box[2:4])])
    seam={*controls[0][:2],*controls[-1][-2:]}
    return result,not anchors.intersection(handles|seam)

prev={(h,d,fin):j for h,d,_,fin,_,_,j in json.loads((q/'proof.json').read_bytes())['rows']}
counts=Counter()
result=[]
for row in json.load(sys.stdin)['rows']:
    if not row['h'].startswith('47b2b860'):continue
    for m in row['local']:
        if not any(k[1]==m['digest'] for k in prev):continue
        (face,)=m['diagnostic']['candidate']
        assert face['wholeTopo'] and face['fullRosters']
        for l in face['loops']:
            assert l['exactOwnLinks']
            j,independent=test(l['curve'],prev.pop((row['h'],m['digest'],l['fin'])))
            counts.update(x[2] if len(x)==5 else x[-1] for x in j)
            counts['admitted by moving only shared control']+=sum(len(x)==5 and x[-1] for x in j)
            result.append([row['h'],m['digest'],l['fin'],independent,j])
assert not prev and len(result)==4 and sum(n for k,n in counts.items() if k!='admitted by moving only shared control')==60
print(json.dumps(dict(counts=counts,rows=result),sort_keys=True,separators=(',',':')))
