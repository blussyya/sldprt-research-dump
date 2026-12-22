from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from math import isqrt
from pathlib import Path
import json
import struct
import sys

P = Path(sys.argv[1])
prior = {r['h']:r for r in json.loads((P/'proof.json').read_bytes())}


def floor_bin(q):
    assert q>0
    b=q.numerator.bit_length()-q.denominator.bit_length()
    return b-(q<Q(2)**b)


def rnd(x,p):
    if not x:
        return Q(0)
    e=floor_bin(abs(x))
    assert -120<e<120
    u=Q(2)**(e-p+1)
    y=abs(x)/u
    a,b=divmod(y.numerator,y.denominator)
    c=(2*b>y.denominator) or (2*b==y.denominator and bool(a&1))
    z=(a+c)*u
    return z if x>0 else -z


def metres_f64(w):
    v=struct.unpack('>d',bytes.fromhex(w))[0]
    return Q(v)


def square_mag(a):
    return sum(x*x for x in a)


def ceil_am(squared):
    assert squared>=0
    scaled=squared*(10**36)
    q=isqrt(scaled.numerator//scaled.denominator)
    return q if q*q==scaled else q+1


def controls():
    for p in (24,53):
        ulp=Q(1,2**(p-1))
        assert rnd(1+ulp/2,p)==1
        assert rnd(1+ulp*Q(3,2),p)==1+2*ulp
        assert rnd(-1-ulp/2,p)==-1
        assert rnd(1+ulp/3,p)==1
        assert rnd(1+2*ulp/3,p)==1+ulp
        assert rnd(2-ulp/2,p)==2


controls()
math_fields={'POINT':('pvec',),'PLANE':('pvec',),'CYLINDER':('pvec','radius'),
             'LINE':('pvec',),'CIRCLE':('centre','radius')}
out=[]
for r in json.load(sys.stdin):
    q=prior.pop(r['h'])
    assert all(r[k]==q[k] for k in ('group','code','cfg','stream','frame','route','body'))
    expected=q['orderedLoops']
    geom={x['id']:x for x in r['geometry']}
    actual=set()
    for loop in expected:
        actual.add(loop['surface'])
        for f in loop['fins']:
            actual.add(f['curve'])
            actual.update(f[k] for k in ('startPoint','endPoint') if k in f)
    assert set(k for k,x in geom.items() if x['type'] in math_fields)==actual
    H=[(t,scale,p) for t,scale,p in [('metre binary64',1,53),('millimetre binary64',1000,53),
                                    ('metre binary32',1,24),('millimetre binary32',1000,24)]]
    masks=defaultdict(lambda:defaultdict(lambda: defaultdict(int)))
    rows=[]
    for k in sorted(actual):
        n=geom[k]
        t=n['type']
        for f in math_fields[t]:
            X=tuple(map(metres_f64,n['v'][f]))
            s=n['s'][f]
            assert s[1]-s[0]==8*len(X) and len(X) in (1,3)
            assert f!='radius' or X[0]>0
            rec={}
            for name,u,width in H:
                U=tuple(rnd(x*u,width)/u for x in X)
                delta=square_mag(tuple(a-b for a,b in zip(U,X,strict=True)))
                eq=[a==b for a,b in zip(X,U,strict=True)]
                end=[a==rnd(b,53) for a,b in zip(X,U,strict=True)]
                z=masks[name][t]
                z['fields']+=1
                z['words']+=len(X)
                z['numericZeros']+=sum(a==0 for a in X)
                z['changedExactPhysicalWords']+=eq.count(False)
                z['changedAfterMetreBinary64ReturnWords']+=end.count(False)
                z['maxFieldDisplacementAttometresCeil']=max(z['maxFieldDisplacementAttometresCeil'],ceil_am(delta))
                rec[name]=[eq,end,ceil_am(delta)]
            rows.append([k,t,f,s,rec])
    summary={a:{b:dict(n) for b,n in grp.items()} for a,grp in masks.items()}
    assert all(v['changedExactPhysicalWords']==0 for v in summary['metre binary64'].values())
    assert all(v['maxFieldDisplacementAttometresCeil']==0 for v in summary['metre binary64'].values())
    out.append(dict(source=r['h'],frame=r['frame'],route=r['route']['kind'],code=r['code'],
                    report=summary,rows=rows))
assert not prior
print(json.dumps(sorted(out,key=lambda row:row['source']),sort_keys=True,separators=(',',':')))
