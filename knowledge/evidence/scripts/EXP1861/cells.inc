from math import nextafter,inf
from itertools import product

def Rcell(x):
    n=float(x)
    assert Q(n)==x
    return (Q(nextafter(n,-inf))+x)/2,(x+Q(nextafter(n,inf)))/2

def extremes(xs):
    xs=list(xs)
    return min(xs),max(xs)

def safe_sum(xs):
    v=list(xs)
    return sum(x[0] for x in v),sum(x[1] for x in v)

def m_box(A,B):
    return extremes(x*y for x,y in product(A,B))

def sq_box(A):
    lo,hi=A
    return (min(lo*lo,hi*hi) if lo*hi>0 else 0),max(lo*lo,hi*hi)

def diff_box(A,B):
    return A[0]-B[1],A[1]-B[0]

def side_of(B,v):
    return -1 if B[1]<v else 1 if B[0]>v else 0

def abs_bound(A):
    l,h=A
    return (min(abs(l),abs(h)) if l*h>0 else Q(0)),max(abs(l),abs(h))

def exact_unit_in_cells(v,box):
    norm=sq(v)
    assert norm>0
    for x,I in zip(v,box):
        if x<0: I=(-I[1],-I[0]);x=-x
        if x==0:
            if not I[0]<=0<=I[1]:return False
        elif I[1]<0 or max(I[0],0)**2*norm>x*x or I[1]**2*norm<x*x:
            return False
    return True

def scalar_projection_boxes(N,P):
    return safe_sum(m_box((n,n),p) for n,p in zip(N,P))

def point_in_box_for_projection(N,P,h):
    start=[b[0] if n>=0 else b[1] for n,b in zip(N,P)]
    end=[b[1] if n>=0 else b[0] for n,b in zip(N,P)]
    a,b=dot(N,start),dot(N,end)
    assert a<=h<=b
    t=(h-a)/(b-a) if b>a else Q(0)
    q=tuple(x+t*(y-x) for x,y in zip(start,end))
    assert dot(N,q)==h and all(a<=v<=b for v,(a,b) in zip(q,P))
    return q

def rounding_check(z):
    O,N,X=[words(v) for v in z['plane']]
    Oi,Ni,Xi=[list(map(Rcell,x)) for x in [O,N,X]]
    N2=safe_sum(map(sq_box,Ni));X2=safe_sum(map(sq_box,Xi))
    NX=safe_sum(m_box(a,b) for a,b in zip(Ni,Xi))
    assert N2[0]>0 and X2[0]>0 and dot(N,X)==0
    witnessN=exact_unit_in_cells(N,Ni); witnessX=exact_unit_in_cells(X,Xi)
    box_frames=[side_of(N2,1),side_of(X2,1),side_of(NX,0)]
    xyz=[words(v) for v in z['xyz']]; fin=[words(v) for v in z['fin']]
    assert xyz==fin and all(a[2]==b[2] for a,b in zip(z['xyz'],z['fin']))
    out=[]
    pointboxes=[list(map(Rcell,x)) for x in fin]
    for q,Q in zip(fin,pointboxes):
        r=safe_sum(m_box(n,diff_box(p,o)) for n,p,o in zip(Ni,Q,Oi))
        corners=safe_sum(extremes(n*(p-o) for n,p,o in product(*z)) for z in zip(Ni,Q,Oi))
        assert corners==r and r[0]<=dot(N,sub(q,O))<=r[1] and dot(N,sub(q,O))>0
        a,b=abs_bound(r)
        out.append({'boxResidualSign':side_of(r,0),'distanceLowerExponent':norm_bands((a*a/N2[1],b*b/N2[0]))[0],
                    'distanceUpperExponent':norm_bands((a*a/N2[1],b*b/N2[0]))[1]})
    C=[scalar_projection_boxes(N,P) for P in [Oi,*pointboxes]]
    lo,hi=max(x[0] for x in C),min(x[1] for x in C)
    simultaneous=False
    if lo<=hi:
        h=(lo+hi)/2
        rr=[point_in_box_for_projection(N,P,h) for P in [Oi,*pointboxes]]
        assert all(dot(N,sub(p,rr[0]))==0 for p in rr[1:])
        simultaneous=True
    return {'normalUnitReferenceUnitDotBoxSigns':box_frames,'individuallyRenormalizedDirectionsFitCells':[witnessN,witnessX],
            'orthonormalWitnessInCells':witnessN and witnessX,
            'twoBoundPointUses':out,'commonCoplanarWitnessWithFixedRawNormal':simultaneous,
            'commonCoplanarAndOrthonormalWitness':simultaneous and witnessN and witnessX}
