"""Resolve plane-torus endpoint signs in exact raw binary64 arithmetic."""
from collections import Counter
from fractions import Fraction as F
from math import isqrt, nextafter
from pathlib import Path
import json
import sys

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(a,y):return [x*y for x in a]
def sign(x):return (x>0)-(x<0)
def raw(a):return list(map(F,a))
def algebraic_sign(k,l,q):
    """Sign of k + l sqrt(q) with positive rational q."""
    i,j=sign(k),sign(l)
    if not i:return j
    if not j or i==j:return i
    return i*sign(k*k-l*l*q)
def root_bounds(q):
    assert q>=0
    m=2**256
    k=isqrt(q.numerator*m*m//q.denominator)
    return F(k,m),F(k+1,m)
def outward(x,d):
    return nextafter(float(x),float('inf')if d>0 else float('-inf'))

def cross(a,b):
    return [a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3]for j in range(3)]
def iv(x):return x,x
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def neg(a):return -a[1],-a[0]
def minus(a,b):return plus(a,neg(b))
def times(a,b):
    v=[x*y for x in a for y in b]
    return min(v),max(v)
def divide(a,b):
    assert b[0]>0
    return times(a,(1/b[1],1/b[0]))
def squared(a):
    l,h=sorted([a[0]*a[0],a[1]*a[1]])
    return (0 if a[0]<=0<=a[1]else l),h
def sqrt_iv(a):
    assert a[0]>=0
    return root_bounds(a[0])[0],root_bounds(a[1])[1]
def isum(a):
    a=list(a)
    return sum(x[0]for x in a),sum(x[1]for x in a)

def audit(row):
    r=row['raw'];T,a,P,n=map(raw,(r['center'],r['torusAxis'],r['planePoint'],r['planeNormal']))
    R=F(r['R']);rr=F(r['r']);aa=dot(a,a);nn=dot(n,n);na=dot(n,a);D=dot(sub(P,T),n)
    assert aa>0 and nn>0 and R>rr>0
    B2=na*na/aa
    vals=[];data=[]
    for v in r['vertices']:
        x=sub(raw(v),T);xa=dot(x,a);q=sub(x,mul(a,xa/aa));Q=dot(q,q);N=dot(n,q)
        if Q==0:
            vals.append(dict(status='singular radial endpoint'));continue
        part=(rr*rr-R*R)*N*N/Q+rr*rr*B2-D*D
        ds=algebraic_sign(2*D*R*N,part,Q)
        ph=algebraic_sign(N*xa-na*Q,na*R,Q)
        # Compare the source point with the normalized supports independently.
        q0,q1=root_bounds(Q)
        s0,s1=sorted([q0-R,q1-R])
        lb=0 if s0<=0<=s1 else min(s0*s0,s1*s1);ub=max(s0*s0,s1*s1)
        z2=xa*xa/aa
        e0,e1=root_bounds(lb+z2)[0]-rr,root_bounds(ub+z2)[1]-rr
        n0,n1=root_bounds(nn);pr=dot(sub(raw(v),P),n)
        p0,p1=sorted((pr/n0,pr/n1))
        data.append((raw(v),q,Q,N,ph,ds))
        vals.append(dict(discriminant=ds,branch=ph,torusResidualMetres=[outward(e0,-1),outward(e1,1)],
                         planeResidualMetres=[outward(p0,-1),outward(p1,1)]))
    candidate=None
    if len(data)==2 and all(v[5]>0 for v in data)and data[0][4]*data[1][4]<0:
        np=sub(n,mul(a,na/aa));M=dot(np,np)
        b2=(rr*rr-R*R)*M+rr*rr*B2-D*D
        extrema=[algebraic_sign(b2,2*D*R*s,M)for s in (1,-1)]
        quadrants=[sign(dot(cross(np,v[1]),a))for v in data]
        orient=(1 if r['torusSlot']==0 else -1)*(1 if r['edgeSense']else -1)
        for k in r['supports']:orient*=(-1 if k=='-'else 1)
        directions=[orient*v[4]for v in data]
        candidate=dict(extrema=extrema,quadrants=quadrants,directions=directions,status='window refused')
        if extrema==[1,1]:
            candidate['status']='no root merger'
        elif 0 in extrema:
            candidate['status']='extremal tangency'
        elif extrema==[-1,-1]and (0 in quadrants or quadrants[0]!=quadrants[1]):
            candidate['status']='different angular windows'
        else:
            target_upper=(-quadrants[0]*directions[0]>0)if extrema==[-1,-1]else extrema[0]<0
            aa0=R*R-rr*rr
            v=D*R;g=v*v+aa0*(rr*rr*B2-D*D)
            assert g>0
            g0,g1=root_bounds(g)
            target=tuple((v+x)/aa0 for x in ([g0,g1]if target_upper else[-g1,-g0]))
            peak=root_bounds(M)[0]
            assert -peak<target[0]<=target[1]<peak
            endpoint_bounds=[]
            for vertex,q,Q,N,branch,_ in data:
                rho=root_bounds(Q);A=divide(iv(N),rho);B=divide(iv(na),root_bounds(aa))
                disc=minus(times(iv(rr*rr),plus(squared(A),squared(B))),
                           squared(minus(iv(D),times(iv(R),A))))
                if disc[0]<=0:
                    endpoint_bounds.append(None);continue
                j=times(iv(branch),sqrt_iv(disc))
                n2=plus(squared(A),squared(B));k=minus(iv(D),times(iv(R),A))
                radius=plus(iv(R),divide(minus(times(A,k),times(B,j)),n2))
                z=divide(plus(times(B,k),times(A,j)),n2)
                unit_a=[divide(iv(x),root_bounds(aa))for x in a]
                unit_q=[divide(iv(x),rho)for x in q]
                w=[plus(iv(x),plus(times(r0,radius),times(a0,z)))for x,r0,a0 in zip(T,unit_q,unit_a)]
                er=sqrt_iv(isum(squared(minus(x,iv(y)))for x,y in zip(w,vertex)))
                endpoint_bounds.append(outward(er[1],1))
            # Build the merger's radial ray without an inverse trigonometric call.
            ext=[divide(iv(x),root_bounds(M))for x in np]
            y=[divide(iv(x),root_bounds(aa*M))for x in cross(a,np)]
            cosine=divide(target,root_bounds(M))
            sine=sqrt_iv(minus(iv(1),squared(cosine)))
            trig_sign=quadrants[0]if extrema==[-1,-1]else directions[0]*(-1 if target_upper else 1)
            ray=[plus(times(x,cosine),times(iv(trig_sign),times(z,sine)))for x,z in zip(ext,y)]
            def det_i(x,y):
                v=[minus(times(x[(j+1)%3],y[(j+2)%3]),times(x[(j+2)%3],y[(j+1)%3]))for j in range(3)]
                return isum(times(k,iv(w))for k,w in zip(v,a))
            def ang_half(start,end,direction):
                z=times(iv(direction),det_i(start,end))
                if z[0]>0:return 0
                if z[1]<0:return 1
                return None
            chart=Counter();chart_support_bound=0
            for point in row['chart']:
                x=sub(raw(point),T);xa=dot(x,a);q=sub(x,mul(a,xa/aa));Q=dot(q,q)
                if not Q:chart['uncertain']+=1;continue
                N=dot(n,q);br=algebraic_sign(N*xa-na*Q,na*R,Q)
                if not br:chart['uncertain']+=1;continue
                j=[v[4]for v in data].index(br)
                qr=[iv(x)for x in q];start=[iv(x)for x in data[j][1]]
                direction=directions[0]
                m0=ang_half(start,qr,direction);m1=ang_half(start,ray,direction)
                if m0 is None or m1 is None:chart['uncertain']+=1;continue
                if m0!=m1:inside=m0<m1
                else:
                    delta=times(iv(direction),det_i(qr,ray))
                    if delta[0]>0:inside=True
                    elif delta[1]<0:inside=False
                    else:chart['uncertain']+=1;continue
                chart['inside' if inside else 'outside']+=1
                radial=minus(root_bounds(Q),iv(R))
                torus=minus(sqrt_iv(plus(squared(radial),iv(xa*xa/aa))),iv(rr))
                plane=divide(iv(dot(sub(raw(point),P),n)),root_bounds(nn))
                chart_support_bound=max(chart_support_bound,*(abs(v)for v in torus+plane))
            candidate.update(status='directed first merger',targetUpper=target_upper,
                mergerA=[outward(target[0],-1),outward(target[1],1)],endpointBoundsMetres=endpoint_bounds,chart=chart,chartSupportUpperMetres=outward(chart_support_bound,1))
    keep=('h','group','edge','curve','code','prior','prevDirections','rawDigest')
    return {**{k:row[k]for k in keep},'endpoints':vals,'candidate':candidate}

assert [algebraic_sign(k,l,F(4))for k,l in [(2,-1),(-2,1),(3,-1),(-3,1),(1,-1),(-1,1),(0,0)]]==[0,0,1,-1,-1,1,0]
rows=[audit(json.loads(l))for l in Path(sys.argv[1]).open()]
assert len(rows)==301
print(json.dumps(rows,separators=(',',':')))
