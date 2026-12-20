"""Compare stored wrapper bounds to the native intersection chart."""
import json
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path
import sys

EDGE_IDS={4349,4353,4369,4381,6264,8204,8236}
def same(a,b):
    return all(float(x).hex()==float(y).hex() for x,y in zip(a,b)) and len(a)==len(b)
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(a,b):return [x*b for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3] for j in range(3)]
def axis(s):return [D(k) for k,m in zip(s[0],s[1]) for _ in range(m)]
def de_boor(a,k,d,t):
    j=max(i for i in range(d,len(a)) if k[i]<=t)
    q=a[j-d:j+1]
    for s in range(1,d+1):
        for r in range(d,s-1,-1):
            i=j-d+r
            l=(t-k[i])/(k[i+d+1-s]-k[i])
            q[r]=add(mul(q[r-1],1-l),mul(q[r],l))
    return q[d]
def derive(a,k,d):
    return [mul(sub(z,y),D(d)/(k[i+d+1]-k[i+1]))
            for i,(y,z) in enumerate(zip(a,a[1:]))]
def make_eval(s):
    assert not s['rat'] and s['dim']==3
    nu,nv=s['nu'],s['nv'];p,q=s['degree']
    U,V=[axis(k) for k in zip(s['knots'],s['mult'])]
    H=[[list(map(D,s['H'][(i*nv+j)*3:(i*nv+j+1)*3])) for j in range(nv)] for i in range(nu)]
    def eval(u,v):
        vv=[de_boor(h,V,q,v) for h in H]
        dw=[de_boor(derive(h,V,q),V[1:-1],q-1,v) for h in H]
        return de_boor(vv,U,p,u),de_boor(derive(vv,U,p),U[1:-1],p-1,u),de_boor(dw,U,p,u)
    return eval,(U[p],U[nu]),(V[q],V[nv])
def charts(q,prec,details=False):
    a=q['paramArchive']; s=q['raw']
    with localcontext() as ctx:
        ctx.prec=prec
        e,ku,kv=make_eval(s)
        x=[list(map(D,z))for z in a['xyz']]
        diffs=[sub(b,a) for a,b in zip(x,x[1:])]
        a2=[dot(z,z) for z in diffs]
        lens=[v.sqrt() for v in a2]
        o,ax=list(map(D,s['O'])),list(map(D,s['A']))
        k2=dot(ax,ax);rr=D(s['R'])
        estimate=[q['seeds'][0],*[uv for uv,pt in q['chart']],q['seeds'][1]]
        assert len(estimate)==len(x)
        T=[];checks=[]; sites=[]
        for k,((u0,v0),X) in enumerate(zip(estimate,x)):
            u,v=D(u0),D(v0)
            if k==0:v=kv[0]
            elif k==len(estimate)-1:v=kv[1]
            assert ku[0]<=u<=ku[1] and kv[0]<=v<=kv[1]
            for _ in range(12):
                P,du,dv=e(u,v);d=sub(P,o);r=sub(d,mul(ax,dot(d,ax)/k2))
                g=dot(r,r)-rr*rr
                slope=2*dot(r,du)
                if not slope:raise ArithmeticError('zero cylinder derivative')
                if k in (0,len(estimate)-1): u-=g/slope
                else:
                    chord=add(diffs[k-1],diffs[k])
                    h=dot(sub(P,X),chord)
                    f=2*dot(r,dv)
                    hu,hv=dot(du,chord),dot(dv,chord)
                    det=slope*hv-f*hu
                    if not det:raise ArithmeticError('nontransverse chart position')
                    u-=(g*hv-h*f)/det
                    v-=(h*slope-g*hu)/det
            assert ku[0]<=u<=ku[1] and kv[0]<=v<=kv[1]
            sites.append([u,v])
            P,du,dv=e(u,v);ds=sub(P,o);r=sub(ds,mul(ax,dot(ds,ax)/k2))
            t=cross(cross(du,dv),r)
            if q['orient']['ordered'][0]!='B_SURFACE':t=mul(t,-1)
            if a['splineSense']!=a['cylinderSense']:t=mul(t,-1)
            T.append(t)
            checks.append(dot(sub(P,X),sub(P,X)).sqrt())
        dot_signs=[[int(dot(T[i],d)>0)-int(dot(T[i],d)<0),int(dot(T[i+1],d)>0)-int(dot(T[i+1],d)<0)]
                   for i,d in enumerate(diffs)]
        assert all(a==1 and b==1 for a,b in dot_signs)
        f=D(a['cs']); t=D(a['cp'])
        for i,L in enumerate(lens):
            if i:f*=dot(T[i],diffs[i-1])*L/(dot(T[i],diffs[i])*lens[i-1])
            t+=L*f
        if details:return sites
        return t-D(a['wrap'][1]),max(checks), sum(lens)+D(a['cp'])-D(a['wrap'][1])

def collect(q):
    a=q['paramArchive']
    if not (a['wrap'] and a['n']==len(a['xyz']) and a['n']>1):return
    x=a['xyz'];t=q['rawTrimXYZ'];L=a['lim']
    if any(not z for z in L):return
    ll=all(z['type']=='L' and len(z['vecs'])==1 for z in L)
    p=[x[0],x[-1]]
    both=ll and all(same(z['vecs'][0],b) for z,b in zip(L,p))
    wrap=[same(v,z)for v,z in zip(t,p)]
    rv=[same(v,z)for v,z in zip(t,reversed(p))]
    order=1 if a['tb']=='+' else -1
    param0=(a['wrap'][0] if order>0 else a['wrap'][1])
    return dict(h=q['h'],edge=q['edge'],config=q['config'],code=q['code'],
                chartPoints=len(x),llAnchors=both,wrapMatches=wrap,reverseWrapMatches=rv,
                parameter0=param0,baseMatch=param0==a['cp'],
                sense=q['orient']['edgeSense'],
                wholeArchiveSpan=both and (all(wrap) if order>0 else all(rv)) and param0==a['cp'])

