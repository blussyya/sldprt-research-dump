"""Bound the native offset/plane root using local exact spline hulls."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from math import comb
import json
from pathlib import Path
import struct

import mpmath as m

iv=m.iv
F=lambda x: Q(struct.unpack('<d',bytes.fromhex(x))[0])
S=lambda q: iv.mpf(q.numerator)/q.denominator
dot=lambda a,b: sum(x*y for x,y in zip(a,b))
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
plus=lambda a,b:[x+y for x,y in zip(a,b)]
norm=lambda a:iv.sqrt(sum(x**2 for x in a))
sgn=lambda x:1 if x.a>0 else -1 if x.b<0 else 0
T=lambda a:list(map(list,zip(*a)))


def ceil_zm(x):
    sign,mant,exponent,_=x._mpi_[1]
    assert not sign
    n=mant*10**21
    return n<<exponent if exponent>=0 else (n+(1<<-exponent)-1)//(1<<-exponent)


def floor_zm(x):
    sign,mant,exponent,_=x._mpi_[0]
    assert not sign
    n=mant*10**21
    return n<<exponent if exponent>=0 else n//(1<<-exponent)


@lru_cache(None)
def inverse_bernstein(p):
    x=[Q(j,p) for j in range(p+1)] if p else [Q(0)]
    A=[[Q(comb(p,i))*t**i*(1-t)**(p-i) for i in range(p+1)] +
       [Q(j==i) for i in range(p+1)] for j,t in enumerate(x)]
    for i in range(p+1):
        d=A[i][i]; A[i]=[v/d for v in A[i]]
        for j in range(p+1):
            if j!=i:
                d=A[j][i]; A[j]=[a-d*b for a,b in zip(A[j],A[i])]
    return T([q[p+1:] for q in A])


def basis(U,p,t):
    n=len(U)-p-1
    k=min(n-1,bisect_right(U,t)-1)
    if not p<=k<n or not U[p]<=t<=U[n]:
        raise ValueError('out of occupied domain')
    a=[[Q(i==j) for j in range(p+1)] for i in range(p+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            d=U[i+p-r+1]-U[i]
            if not d: raise ValueError('degenerate de Boor denominator')
            h=(t-U[i])/d
            a[j]=[(1-h)*v+h*w for v,w in zip(a[j-1],a[j])]
    return {k-p+j:v for j,v in enumerate(a[p]) if v}


@lru_cache(8192)
def coefficients(U,p,a,b):
    if a==b:return (basis(U,p,a),)
    xs=[a+(b-a)*Q(j,p) for j in range(p+1)] if p else [a]
    if any(a<t<b for t in U):
        raise ValueError('box crosses a knot')
    values=[basis(U,p,t) for t in xs]
    result=[]
    for lin in T(inverse_bernstein(p)):
        r=defaultdict(Q)
        for w,vals in zip(lin,values):
            for i,v in vals.items():r[i]+=w*v
        result.append({k:v for k,v in r.items() if v})
    return tuple(result)


def differentiate(n,axis):
    C,K,D=n
    if axis==1:C=T(C)
    p=D[axis];U=K[axis]
    if p==0:raise ValueError('zero degree for second derivative hull')
    out=[]
    for i,(x,y) in enumerate(zip(C,C[1:])):
        den=U[i+p+1]-U[i+1]
        if den==0: raise ValueError('vanishing derivative knot span')
        out.append([tuple((w-v)*p/den for v,w in zip(a,b)) for a,b in zip(x,y)])
    K=list(K);K[axis]=U[1:-1]
    D=list(D);D[axis]-=1
    return (out if axis==0 else T(out),tuple(K),tuple(D))


def hull(net,a,b):
    C,K,D=net
    if any(l<K[i][D[i]] or u>K[i][len(K[i])-D[i]-1] or l>u for i,(l,u) in enumerate((a,b))):
        raise ValueError('out of occupied domain')
    sa=sorted(set(a)|{t for t in K[0] if a[0]<t<a[1]})
    sb=sorted(set(b)|{t for t in K[1] if b[0]<t<b[1]})
    def segments(s):return list(zip(s,s[1:])) or [(s[0],s[0])]
    P=[]
    for x in segments(sa):
        A=coefficients(K[0],D[0],*x)
        for y in segments(sb):
            B=coefficients(K[1],D[1],*y)
            idx={j for v in B for j in v}
            for u in A:
                H={j:[sum(w*C[i][j][k] for i,w in u.items()) for k in range(3)] for j in idx}
                for v in B:
                    P.append([sum(w*H[j][k] for j,w in v.items()) for k in range(3)])
    return [iv.mpf([S(min(s)).a,S(max(s)).b]) for s in zip(*P)]


def solve_record(r,max_depth=5):
    if r.get('refuse'):return {'status':r['refuse']}
    raw=r['stored']; D=tuple(raw['degrees']);u,v=raw['grid']
    P=[F(x) for x in raw['controls']]
    assert len(P)==u*v*3
    C=[[tuple(P[(i*v+j)*3:(i*v+j+1)*3]) for j in range(v)] for i in range(u)]
    K=tuple(tuple(F(x) for n,x in zip(mult,knots) for j in range(n)) for mult,knots in raw['countKnots'])
    for j,n in enumerate((u,v)):
        assert len(K[j])==n+D[j]+1 and K[j]==tuple(sorted(K[j]))
        for t in set(K[j][D[j]+1:-(D[j]+1)]):
            if K[j][D[j]]<t<K[j][-(D[j]+1)] and K[j].count(t)>D[j]-2:
                raise ValueError('basis is not C2 at an interior knot')
    S0=(C,K,D);du=differentiate(S0,0);dv=differentiate(S0,1)
    free=r['free'];fixed=1-free
    second=[[differentiate(du,j),differentiate(dv,j)] for j in (0,1)]
    native_direction=1 if r['seeds'][0][0]<r['seeds'][-1][0] else -1
    n=list(map(lambda x:S(F(x)),raw['normal'])); o=list(map(lambda x:S(F(x)),raw['origin']))
    d=S(F(raw['d']))
    Praw=[[S(F(x)) for x in p] for p in raw['vertices']]
    @lru_cache(4096)
    def evaluate(a,b,mode):
        xy=[a,b] if free==0 else [b,a]
        su,sv=(hull(k,*xy) for k in (du,dv));c=cross(su,sv)
        l=norm(c)
        if l.a<=0:raise ValueError('normal hull includes zero')
        if mode=='df':
            cu,cv=(hull(k,*xy) for k in second[fixed])
            dc=plus(cross(cu,sv),cross(su,cv))
            s=su if fixed==0 else sv
            return dot(n,s)+d*(dot(n,dc)/l-dot(n,c)*dot(c,dc)/l**3)
        if mode=='orientation':
            direction=[]
            for j,s in enumerate((su,sv)):
                cu,cv=(hull(k,*xy) for k in second[j])
                dc=plus(cross(cu,sv),cross(su,cv))
                direction.append([x+d*(y/l-z*dot(c,dc)/l**3) for x,y,z in zip(s,dc,c)])
            X,Y=direction
            normal=cross(X,Y)
            signed_plane=[dot(n,x) for x in direction]
            denom=signed_plane[fixed]
            if not sgn(denom) or norm(normal).a<=0:return 0
            tangent=[native_direction*(x-signed_plane[free]*y/denom) for x,y in zip(direction[free],direction[fixed])]
            ordered=raw['orient']['ordered']
            sense=raw['orient']['sense'][0]*raw['orient']['sense'][1]*raw['orient']['edge']
            target=cross(normal,n) if ordered==['OFFSET_SURF','PLANE'] else cross(n,normal)
            assert ordered in (['OFFSET_SURF','PLANE'],['PLANE','OFFSET_SURF'])
            return sgn(sense*dot(tangent,target))
        x=hull(S0,*xy)
        z=[p+d*q/l for p,q in zip(x,c)]
        if mode=='point':return z
        return dot(n,[p-q for p,q in zip(z,o)])
    seeds=sorted((Q(a),Q(b)) for a,b in r['seeds'])
    if len({t for t,z in seeds})!=65:return {'status':'repeated free parameter'}
    def bracket_box(a,b,z):
        delta=max(z)-min(z)
        centre=(max(z)+min(z))/2
        full_span=K[fixed][-D[fixed]-1]-K[fixed][D[fixed]]
        bracket_count=0
        for factor in (Q(3,4),Q(1),Q(2),Q(4),Q(8),Q(16),Q(32),Q(64),Q(128)):
            radius=max(factor*delta,full_span*Q(1,10**10))
            lo=max(centre-radius,K[fixed][D[fixed]])
            hi=min(centre+radius,K[fixed][-D[fixed]-1])
            if not lo<hi:continue
            fa=evaluate((a,b),(lo,lo),'f')
            fb=evaluate((a,b),(hi,hi),'f')
            if sgn(fa)*sgn(fb)!=-1:continue
            bracket_count+=1
            df=evaluate((a,b),(lo,hi),'df')
            if sgn(df)==sgn(fb):return lo,hi,abs(df).a,min(abs(fa).a,abs(fb).a)
        return bracket_count
    boxes=[]; deepest=0; splits=0; refused=[]
    def seed_at(t,w):
        # This approximation sizes child brackets. It is never evidence.
        for _ in range(9):
            f=evaluate((t,t),(w,w),'f')
            df=evaluate((t,t),(w,w),'df')
            if not sgn(df):break
            fv,dv=float(f.mid),float(df.mid)
            if abs(fv)<1e-15:break
            delta=fv/dv
            w-=Q(delta)
            if not K[fixed][D[fixed]] < w < K[fixed][-D[fixed]-1]:
                raise ValueError('adaptive numerical seed outside occupied domain')
        return w
    def segment(a,x,b,y,depth):
        nonlocal deepest,splits
        deepest=max(deepest,depth)
        try:br=bracket_box(a,b,[x,y])
        except ValueError as e:br=str(e)
        if isinstance(br,tuple):
            boxes.append((a,b,*br))
            return True
        if depth>=max_depth:
            refused.append({'atDepth':depth,'attemptsWithOppositeBoundarySigns':br if isinstance(br,int) else 0,
                            'reason':br if isinstance(br,str) else 'no opposite face signs' if br==0 else 'no strict derivative'})
            return False
        t=(a+b)/2
        try:w=seed_at(t,(x+y)/2)
        except ValueError:w=(x+y)/2
        splits+=1
        return segment(a,x,t,w,depth+1) and segment(t,w,b,y,depth+1)
    for (a,x),(b,y) in zip(seeds,seeds[1:]):
        if not segment(a,x,b,y,0):
            return {'status':'adaptive bracket or derivative refused','acceptedBeforeRefusal':len(boxes),
                    'maxDepth':deepest,'splits':splits,'refused':refused}
    join_count=0
    for (_,b,l0,h0,*_),(a,_,l1,h1,*_) in zip(boxes,boxes[1:]):
        assert a==b
        lo,hi=max(l0,l1),min(h0,h1)
        if not (lo<hi and sgn(evaluate((a,a),(lo,lo),'f'))*sgn(evaluate((a,a),(hi,hi),'f'))==-1):
            return {'status':'shared boundary root not enclosed','acceptedBeforeRefusal':join_count,'maxDepth':deepest,'splits':splits}
        join_count+=1
    def bound_point(a,lo,hi,p,oriented=False):
        side=sgn(evaluate((a,a),(lo,lo),'f'))
        assert side and side*sgn(evaluate((a,a),(hi,hi),'f'))==-1
        for _ in range(61):
            t=(lo+hi)/2
            m=sgn(evaluate((a,a),(t,t),'f'))
            if not m:break
            if m==side:lo=t
            else:hi=t
        z=evaluate((a,a),(lo,hi),'point')
        v=ceil_zm(norm([x-y for x,y in zip(z,p)]))
        return (v,evaluate((a,a),(lo,hi),'orientation')) if oriented else v
    if r['seeds'][0][0]>r['seeds'][-1][0]:Praw.reverse()
    endpoints=[bound_point(a,lo,hi,p,True) for (a,lo,hi),p in zip(
        [(boxes[0][0],*boxes[0][2:4]),(boxes[-1][1],*boxes[-1][2:4])],Praw)]
    uv=raw['nativeUv'][::native_direction]
    inverse_checks=[]
    for p in uv:
        t,z=F(p[free]),F(p[fixed])
        try:inverse_checks.append(evaluate((t,t),(z,z),'orientation'))
        except ValueError:inverse_checks.append(0)
    order=[q[1] for q in endpoints][::native_direction]
    endpoint=[q[0] for q in endpoints][::native_direction]
    inverse_checks=inverse_checks[::native_direction]
    held=[];outside=0
    for w in r.get('witness',[]):
        if w is None:outside+=1;continue
        v,p=w;a=Q(v)
        box=next((b for b in boxes if b[0]<a<b[1]),None)
        if box is None:outside+=1;continue
        held.append(bound_point(a,*box[2:4],[S(F(t)) for t in p]))
    return {'status':'whole root chain','boxes':len(boxes),'joins':join_count,'maxDepth':deepest,'splits':splits,'endpointUpperZeptometres':endpoint,
            'rootEndpointOrientationSigns':order,'inverseVertexParameterOrientationSigns':inverse_checks,
            'heldInOpenCells':len(held),'heldOutsideOrOnCellBoundary':outside,'heldPointUpperZeptometres':max(held,default=None),
            'derivativeLowerZeptometresPerParameter':floor_zm(min(x[4] for x in boxes)),
            'bracketMarginLowerZeptometres':floor_zm(min(x[5] for x in boxes))}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--edge',type=int);p.add_argument('--digits',type=int,default=45);p.add_argument('--flip-offset',action='store_true');a=p.parse_args();iv.dps=a.digits
    for r in map(json.loads,a.input.open()):
        if a.edge is not None and r['edge']!=a.edge:continue
        if a.flip_offset and r.get('stored'):
            x=bytearray.fromhex(r['stored']['d']);x[7]^=128;r['stored']['d']=x.hex()
        try:result=solve_record(r)
        except ValueError as e:result={'status':str(e)}
        raw=r.get('stored') or {}
        out={k:r[k] for k in ('h','code','group','edge','curve')}
        out.update(result)
        if a.flip_offset:out['negativeControl']='reversed stored offset'
        out.update({k:r.get(k) for k in ('nativeDigest','prior')})
        out['storedTolerances']={k:raw.get(k) for k in ('edgeTolerance','vertexTolerances','bodyResolution')}
        print(json.dumps(out,separators=(',',':')),flush=True)
