"""Check torus residual at nearby stationary points on the cylinder."""
import json
from pathlib import Path
import struct
import sys

import mpmath as mp

mp.mp.dps=int(sys.argv[2]) if len(sys.argv)>2 else 90
D=lambda h:mp.mpf(struct.unpack('<d',bytes.fromhex(h))[0])
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
mul=lambda a,s:[x*s for x in a]
sub=lambda a,b:[x-y for x,y in zip(a,b)]
add=lambda a,b:[x+y for x,y in zip(a,b)]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
mag=lambda a:mp.sqrt(dot(a,a))
unit=lambda a:mul(a,1/mag(a))
v=lambda xs:[D(x) for x in xs]

for line in Path(sys.argv[1]).open():
    row=json.loads(line)
    k=row['stored']
    ds={s['type']:s for s in k['supports']}
    c,t=ds['CYLINDER'],ds['TORUS']
    C,A,r=v(c['p']),unit(v(c['a'])),D(c['r'])
    T,U,r0,R=v(t['p']),unit(v(t['a'])),D(t['r']),D(t['R'])
    for s in (k['start'],k['end']):
        ty,pv=s
        if ty!='T':continue
        P=v(pv[0])
        q=sub(P,C)
        z=dot(q,A)
        X=unit(sub(q,mul(A,z)))
        Y=cross(A,X)

        def state(u,w):
            q=add(mul(X,mp.cos(u/r)),mul(Y,mp.sin(u/r)))
            t=add(mul(X,-mp.sin(u/r)),mul(Y,mp.cos(u/r)))
            p=sub(add(C,add(mul(q,r),mul(A,z+w))),T)
            k=dot(p,U)
            b=sub(p,mul(U,k))
            rho=mag(b)
            rho0=sub(p,mul(U,k))
            xy=mag(rho0)
            rr=mp.sqrt((rho-R)**2+k*k)
            N=mul(add(mul(b,(rho-R)/xy),mul(U,k)),1/rr)
            return rr-r0,dot(N,t),dot(N,A)

        def G(u,w):
            return state(u,w)[1:]

        u,w=mp.findroot(G,(mp.mpf(0),mp.mpf(0)),tol=mp.mpf('1e-65'),maxsteps=20)
        rr,du,dw=state(u,w)
        H=mp.matrix([[mp.diff(lambda x:G(x,w)[i],u),mp.diff(lambda x:G(u,x)[i],w)] for i in range(2)])
        eig=mp.eigsy(H,eigvals_only=True)
        assert eig[0]<0<eig[1]
        a=state(0,0)
        print(json.dumps({**{key:row[key] for key in ('h','edge','curve','group','code')},'atStoredAzimuthAndHeightMetres':float(a[0]),
            'stationaryCorrectionMetres':[float(u),float(w)],'stationaryGradientMax':float(max(abs(du),abs(dw))),
            'stationaryDistanceMetres':float(rr),'eigenInverseMetres':list(map(float,eig))},separators=(',',':')))
