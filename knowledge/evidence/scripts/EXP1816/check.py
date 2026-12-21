import json,lzma,sys
from spline import side, exponent
from fractions import Fraction as Q

def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))

def gap(a,b):
    d=sum((x-y)**2 for x,y in zip(a,b))
    return exponent(d) if d else None

[f]=json.load(sys.stdin)
[r]=f['associations']
t=r.pop('trims')
a=json.loads(lzma.open(sys.argv[1]).readline())
assert f==next(x for x in a if (x['h'],x['stream'],x['frame'])==(f['h'],f['stream'],f['frame']))
out=[]; seam=[]
for pair in t:
    assert all(x['edgeCurveWord']=='0001' and x['edgeCurveDecoded']==0 for x in pair)
    for x,peer in [pair,pair[::-1]]:
        u=x.pop('uvCurve')
        model=x.pop('model')
        params=list(map(Q,x.pop('params')))
        xyz=[list(map(Q,p)) for p in x.pop('xyz')]
        own=list(map(Q,x['vertex']))
        own_order=[list(map(Q,peer['vertex'])),own] if x['rawSense']=='+' else [own,list(map(Q,peer['vertex']))]
        x['uvFlags']=[u['dim'],u['rational'],u['periodic']]
        if u['dim']!=(3 if u['rational'] else 2):
            x['verdict']='unsupported UV tuple width'
            continue
        p,n=u['p'],u['n']; k=[Q(v) for v,m in zip(u['knots'][:u['nk']],u['mult'][:u['nk']]) for _ in range(m)]
        uvpts=list(zip(*[iter(map(Q,u['c']))]*u['dim']))
        if u['rational']: assert all(x[-1]>0 for x in uvpts)
        assert len(uvpts)==n and len(k)==n+p+1
        x['degree']=p
        if not k[p]<=min(params)<max(params)<=k[n]:
            x['verdict']='trim parameters outside literal UV knot domain'
            continue
        uv=[side(uvpts,k,p,z) for z in params]
        if u['rational']: uv=[tuple(x/z[-1] for x in z[:-1]) for z in uv]
        if x['surface']=='B_SURFACE': seam.append(uv[0])
        x['endOnCanonicalU']=[str(v[0]) if v[0] in (0,1) else None for v in uv] if x['surface']=='B_SURFACE' else None
        if x['surface']=='PLANE':
            o,N,X=[tuple(map(Q,z)) for z in model]
            if not (sum(i*i for i in N)==sum(i*i for i in X)==1 and sum(i*j for i,j in zip(N,X))==0):
                x['verdict']='peer plane frame is not exactly orthonormal'
                continue
            Y=cross(N,X)
            P=[tuple(i+a*j+b*l for i,j,l in zip(o,X,Y)) for a,b in uv]
        else:
            (du,nu,U),(dv,nv,V)=[(p,n,list(map(Q,k))) for p,n,k in model['axis']]
            bounds=[tuple(map(Q,z)) for z in model['bounds']]
            assert all(x==y for x,y in zip(bounds[:2],bounds[2:]))
            assert bounds[:2]==[(U[du],U[nu]),(V[dv],V[nv])]
            assert p==1 and all(k.count(z)==1 for z in set(k[p+1:n]) if k[p]<z<k[n])
            ts=sorted({*params,*[z for z in k if min(params)<z<max(params)]})
            us=[side(uvpts,k,p,z) for z in ts]
            x['continuousLiteralUvPathInsideSupport']=all(U[du]<=a<=U[nu] and V[dv]<=b<=V[nv] for a,b in us)
            x['allUvPathOnOneUSeam']=any(all(a==z for a,b in us) for z in (U[du],U[nu]))
            P=[]
            raw=list(map(Q,model['control']))
            grid=[[tuple(raw[3*(i*nv+j):3*(i*nv+j+1)]) for i in range(nu)] for j in range(nv)]
            for a,b in uv:
                P.append(side([side(pts,U,du,a) for pts in grid],V,dv,b) if U[du]<=a<=U[nu] and V[dv]<=b<=V[nv] else None)
        x['trimEndpointGapExponents']=[gap(a,b) if a is not None else 'outside' for a,b in zip(P,xyz)]
        x['finGapExponents']=[gap(a,b) if a is not None else 'outside' for a,b in zip(P,own_order)]
        x['reverseFinGapExponents']=[gap(a,b) if a is not None else 'outside' for a,b in zip(P,own_order[::-1])]
    for x in pair: del x['vertex']
    out.extend(pair)
assert seam[0][0]==1 and seam[1][0]==0
print(json.dumps({'rows':out,'seamEndpointVEqual':seam[0][1]==seam[1][1]},separators=(',',':')))
