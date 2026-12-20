"""Measure support residuals and isolate simple generator roots."""
import hashlib
import math
import json
from pathlib import Path
import struct
import sys

import mpmath as mm

mp, iv = mm.mp, mm.iv
mp.dps = int(sys.argv[2]) if len(sys.argv)>2 else 90
iv.dps = 70
D = lambda x: struct.unpack('<d', bytes.fromhex(x))[0]


def exact(x, ctx):
    a, b = D(x).as_integer_ratio()
    return ctx.mpf(a)/ctx.mpf(b)


def dot(u, v):
    return sum(a*b for a,b in zip(u,v))


def sub(u,v):
    return [a-b for a,b in zip(u,v)]


def scale(v,s):
    return [x*s for x in v]


def add(u,v):
    return [a+b for a,b in zip(u,v)]


def unit(v,ctx):
    return scale(v,1/ctx.sqrt(dot(v,v)))


def params(packet,ctx):
    raw={r['type']:r for r in packet['supports']}
    def support(r):
        return ([exact(x,ctx) for x in r['p']],unit([exact(x,ctx) for x in r['a']],ctx),
                exact(r['r'],ctx))
    c,a,r=support(raw['CYLINDER'])
    p,t,s=support(raw['TORUS'])
    return c,a,r,p,t,s,exact(raw['TORUS']['R'],ctx)


def point(pt,c,a,r,p,t,s,R,ctx):
    C=[exact(x,ctx) for x in pt]
    d=sub(C,c)
    l=dot(d,a)
    radial=sub(d,scale(a,l))
    radius=ctx.sqrt(dot(radial,radial))
    base=sub(add(add(c,scale(a,l)),scale(radial,r/radius)),p)
    g=sub(C,p)
    f=dot(g,t)
    nr=ctx.sqrt(dot(sub(g,scale(t,f)),sub(g,scale(t,f))))
    inner=ctx.sqrt((nr-R)**2+f*f)
    b=2*dot(base,a)
    q=dot(base,base)
    m=dot(base,t)
    n=dot(a,t)
    u=q+R**2-s**2
    coeff=[1,2*b,b*b+2*u-4*R**2*(1-n*n),2*u*b-4*R**2*(b-2*m*n),u*u-4*R**2*(q-m*m)]
    return radius-r,inner-s,coeff


def horner(cs,z):
    v=cs[0]
    for c in cs[1:]:v=v*z+c
    return v


def bracket(cs):
    delta=iv.mpf('1e-15')
    abs_limit=iv.mpf('1e-5')
    while delta<=abs_limit:
        lo=-delta
        hi=delta
        q=iv.mpf([lo.a,hi.b])
        slope=horner([4*cs[0],3*cs[1],2*cs[2],cs[3]],q)
        l=horner(cs,lo)
        h=horner(cs,hi)
        if (l<0 and h>0 and slope>0) or (l>0 and h<0 and slope<0):
            return lo,hi,slope>0
        if not (slope>0 or slope<0):
            return None
        delta*=10
    return None


def root(cs):
    B=bracket(cs)
    if B is None:return None
    lo,hi,pos=B
    while hi-lo>iv.mpf('1e-30'):
        m=(lo+hi)/2
        q=horner(cs,m)
        if q>0:
            if pos: hi=m
            else: lo=m
        elif q<0:
            if pos: lo=m
            else: hi=m
        else:
            return None
    return math.nextafter(max(abs(float(lo.a)),abs(float(hi.b))),math.inf)


def stats(items):
    return {
        'count':len(items),
        'cylinderMax':max((r[0] for r in items),default=0),
        'torusMax':max((r[1] for r in items),default=0),
        'mmFloat32DisplacementMax':max((r[2] for r in items),default=0),
        'isolated':sum(r[3] is not None for r in items),
        'axialCorrectionMax':max((r[3] for r in items if r[3] is not None),default=0),
    }


def mm_f32_shift(p):
    xyz=[exact(v,mp) for v in p]
    rounded=[mp.mpf(struct.unpack('<f',struct.pack('<f',float(v*1000)))[0])/1000 for v in xyz]
    dv=sub(xyz,rounded)
    return mp.sqrt(dot(dv,dv))


def measure(p,params_mp,params_iv):
    dr,dt,_=point(p,*params_mp,mp)
    _,_,cs=point(p,*params_iv,iv)
    s=root(cs)
    return float(abs(dr)),float(abs(dt)),float(mm_f32_shift(p)),s


for line in Path(sys.argv[1]).open():
    row=json.loads(line)
    stored=row['stored']
    p0,p1=params(stored,mp),params(stored,iv)
    A,B=stored['start'],stored['end']
    limits=[measure(r[1][0],p0,p1) for r in (A,B)]
    verts=[measure(r[0],p0,p1) for r in stored['vertices']]
    chart=[measure(p,p0,p1) for p in row['chart'][1:-1]]
    hull=[A[1][0],B[1][0]]
    if not stored['edgeSense']:hull.reverse()
    distances=[]
    for p,s in zip(hull,stored['vertices']):
        dv=sub([exact(x,mp) for x in p],[exact(x,mp) for x in s[0]])
        distances.append(float(mp.sqrt(dot(dv,dv))))
    out={k:row[k] for k in ('h','group','code','edge','curve')}
    out['digest']=hashlib.sha256(json.dumps(stored,separators=(',',':')).encode()).hexdigest()
    out['limitTypes']=[A[0],B[0]]
    out['limit']=stats(limits)
    out['limitRows']=limits
    out['vertices']=stats(verts)
    out['vertexToSavedLimitMax']=max(distances)
    out['chartInterior']=stats(chart)
    print(json.dumps(out,separators=(',',':')))
