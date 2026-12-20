"""Check literal constant-U and constant-V splines against the peer plane."""
import json
from math import comb
from pathlib import Path
import sys

text=Path(sys.argv[1]).read_text()
pre,split,_=text.partition('\nprior=')
assert split
ns={}
exec(compile(pre,sys.argv[1],'exec'),ns)
Q=ns['Q']
num=ns['num']
dot=lambda p,q: sum(a*b for a,b in zip(p,q))
sign=lambda x:(x>0)-(x<0)


def bernstein(p,k,t):
    return comb(p,k)*t**k*(1-t)**(p-k)


def coefficients(f,p,a,b):
    ts=[Q(i+1,p+2) for i in range(p+1)]
    rows=[[bernstein(p,j,t) for j in range(p+1)]+[f(a+(b-a)*t)] for t in ts]
    for j in range(p+1):
        pivot=next(i for i in range(j,p+1) if rows[i][j])
        rows[j],rows[pivot]=rows[pivot],rows[j]
        divisor=rows[j][j]
        rows[j]=[x/divisor for x in rows[j]]
        for i in range(p+1):
            if i==j:continue
            k=rows[i][j]
            rows[i]=[x-k*y for x,y in zip(rows[i],rows[j])]
    out=[r[-1] for r in rows]
    for t in [Q(1,2),Q(1,2*p+3),Q(2*p+2,2*p+3)]:
        assert sum(bernstein(p,j,t)*q for j,q in enumerate(out))==f(a+(b-a)*t)
    return out


def contract(s,param,o,n,axis):
    axes,ctrl=s
    nu,nv=(x[1] for x in axes)
    fixed,free=axes[axis],axes[1-axis]
    fixed_index,F=ns['boor_coeff'](fixed,param[axis])
    assert (fixed_index,F)==ns['independent_basis'](fixed,param[axis])
    M=free[1]
    controls=[]
    for j in range(M):
        r=[Q(0)]*4
        for i,w in enumerate(F,fixed_index):
            p=ctrl[i*nv+j if axis==0 else j*nv+i]
            for b in range(4):r[b]+=w*p[b]
        assert r[3]>0
        controls.append(tuple(r))
    p,m,k,original,extended=free
    native=(k[p],k[m])
    typed=(max(native[0],original[0],extended[0]),min(native[1],original[1],extended[1]))
    assert typed[0]<typed[1] and typed[0]<=param[1-axis]<=typed[1]
    a0=(p,m,k,native,native)
    x,y=axes
    expanded=(a0,y) if axis==1 else (x,a0)
    z=dot(o,n)
    signed=tuple(dot(h[:3],n)-h[3]*z for h in controls)
    sample=[]
    verify_count=0
    def q(t,verify=False):
        nonlocal verify_count
        i,W=ns['boor_coeff'](a0,t)
        assert (i,W)==ns['independent_basis'](a0,t)
        f=sum(w*signed[j] for j,w in enumerate(W,i))
        if verify:
            w0=sum(w*controls[j][3] for j,w in enumerate(W,i))
            uv=(param[0],t) if axis==0 else (t,param[1])
            actual=ns['direct_homogeneous']((expanded,ctrl),*uv)
            assert f/w0==dot(actual,n)-z and w0>0
            verify_count+=1
        return f
    free_seed=param[1-axis]
    assert not q(free_seed,True)
    cells=[]
    for i in range(p,m):
        a,b=k[i:i+2]
        if a==b:continue
        h=coefficients(q,p,a,b)
        q((a+b)/2,True)
        a1,b1=max(a,typed[0]),min(b,typed[1])
        clipped=None
        if a1<b1:
            v=h if a1==a and b1==b else coefficients(q,p,a1,b1)
            clipped=[a1!=a or b1!=b,[sign(t) for t in v],sign(q((a1+b1)/2,True))]
        cells.append({'span':i,'fullSigns':[sign(x) for x in h],
                      'fullEndpointLimitSigns':[sign(h[0]),sign(h[-1])],
                      'literalKnotValueSigns':[sign(q(a)),sign(q(b))],
                      'typedClip':clipped,'containsSeedClosed':a<=free_seed<=b,
                      'containsSeedOpen':a<free_seed<b,
                      'probesBelowAboveSeed':([sign(q((a+free_seed)/2,True)),sign(q((free_seed+b)/2,True))]
                                               if a<free_seed<b else None)})
    whole=not any(signed)
    cells_zero=all(not any(x['fullSigns']) for x in cells)
    assert whole==cells_zero
    return {'fixedAxis':'U' if axis==0 else 'V','nativeDegree':p,'signedControlSigns':[sign(x) for x in signed],
            'nativeCells':cells,'wholeNativeInterval':whole,
            'wholeTypedInterval':all(not any(x['typedClip'][1]) for x in cells if x['typedClip']) and
                                 not q(typed[0],True) and not q(typed[1],True),
            'seedCellOpenZeros':sum(x['containsSeedOpen'] and not any(x['fullSigns']) for x in cells),
            'exactUncontractedSpotChecks':verify_count}


out=[]
for j in json.load(sys.stdin):
    error,s=ns['make_shape'](j['shape'])
    assert not error
    u,v=map(lambda x:num(bytes.fromhex(x)),j['uv'])
    point=ns['evaluate'](s,u,v)
    assert point==ns['direct_homogeneous'](s,u,v)==ns['evaluate'](s,u,v,alternate=True)
    raw=[bytes.fromhex(x) for x in j['xyz']]
    assert point!=tuple(map(num,raw)) and ns['rounded'](point,raw)
    assert all(ns['rounding_cell'](x,b) for x,b in zip(point,raw))
    o,n=([num(bytes.fromhex(x)) for x in j[k]] for k in ['origin','normal'])
    assert any(n)
    r=dot(tuple(x-y for x,y in zip(point,o)),n)
    sg=sign(r)
    if r:
        a=abs(r);p=a.numerator.bit_length()-a.denominator.bit_length();p-=a<Q(2)**p
        assert Q(2)**p<=a<Q(2)**(p+1);band=[p,p+1]
    else:band=None
    def match(w):
        return w is not None and tuple(num(bytes.fromhex(x)) for x in w)==point
    endpoints=[i for i,v in enumerate(j['fin']) if match(v)]
    limits=[[i,k] for i,row in enumerate(j['limit']) for k,v in enumerate(row) if match(v)]
    axes=[contract(s,(u,v),o,n,i) for i in range(2)] if not sg else []
    out.append({'sign':sg,'exactFINPointMatches':endpoints,'exactLimitPointMatches':limits,
                'unnormalizedDotPowerOfTwoBand':band,
                'roundedXYZBitsEqual':True,'unroundedXYZNotEqual':True,'isoAxes':axes})
print(json.dumps(out,separators=(',',':')))
