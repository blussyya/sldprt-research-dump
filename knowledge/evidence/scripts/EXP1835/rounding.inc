from itertools import product
from math import nextafter,inf,isfinite

def cell(x):
    d=float(x)
    assert isfinite(d) and Q(d)==x
    a,b=nextafter(d,-inf),nextafter(d,inf)
    assert isfinite(a) and isfinite(b)
    return (Q(a)+x)/2,(Q(b)+x)/2

def ext(seq):
    s=list(seq)
    return (min(s),max(s))

def minus_box(a,b):
    return a[0]-b[1],a[1]-b[0]

def div_box(a,b):
    assert 0<b[0]<=b[1]
    return ext(x/y for x,y in product(a,b))

def intersect(xs):
    xs=list(xs)
    return max(a for a,b in xs),min(b for a,b in xs)

def boxgap(q):
    a,b=q
    if a<=b:return None
    d=a-b
    k=d.numerator.bit_length()-d.denominator.bit_length()
    k-=d<Q(2)**k
    assert Q(2)**k<=d<Q(2)**(k+1)
    return k

def rounding_test(x,rational):
    raw=[[tuple(Q(int(w),1<<1074) for w in t) for t in q] for q in x['profiles']]
    assert len(raw)==x['n'] and all(a[3]==b[3]>0 for a,b in raw)
    rows=[[tuple(map(cell,t[:3]))+(cell(t[3]) if rational else (Q(1),Q(1)),) for t in q] for q in raw]
    assert all(a[3]==b[3] and a[3][0]>0 for a,b in rows)
    broad=[]; shared=[]; ranges=[]
    for A,B in rows:
        a,b=A[3],B[3]
        broad.append([minus_box(div_box(B[i],b),div_box(A[i],a)) for i in range(3)])
        RG=[minus_box(B[i],A[i]) for i in range(3)]
        shared.append([div_box(r,a) for r in RG])
        ranges.append(RG)
    P=[intersect(t) for t in zip(*broad)]
    S=[intersect(t) for t in zip(*shared)]
    assert all(p[0]<=s[0] and s[1]<=p[1] for p,s in zip(P,S))
    def witness(trans):
        for (A,B),R in zip(rows,ranges):
            W=[A[3]]
            for shift,(lo,hi) in zip(trans,R):
                if shift==0:
                    if not lo<=0<=hi:return False
                else:W.append(ext((lo/shift,hi/shift)))
            a,b=intersect(W)
            if a>b:return False
            w=(a+b)/2
            assert A[3][0]<=w<=A[3][1] and B[3][0]<=w<=B[3][1]
            for j,shift in enumerate(trans):
                L,R=intersect([A[j],(B[j][0]-w*shift,B[j][1]-w*shift)])
                assert L<=R
                ha=(L+R)/2;hb=ha+w*shift
                assert A[j][0]<=ha<=A[j][1] and B[j][0]<=hb<=B[j][1] and (hb-ha)/w==shift
        return True
    candidates=[]
    if all(a<=b for a,b in S):
        mid=tuple((a+b)/2 for a,b in S)
        candidates=list(dict.fromkeys([mid,*product(*[(a,t,b) for (a,b),t in zip(S,mid)]),
          *[tuple(min(hi,max(lo,q)) for (lo,hi),q in zip(S,sub(proj(v),proj(u)))) for u,v in raw]]))
    trial=next((i for i,p in enumerate(candidates,1) if witness(p)),None)
    return {'rational':rational,'pairedControls':len(rows),'broadAxisGapExponents':[boxgap(x) for x in P],
            'sharedWeightAxisGapExponents':[boxgap(x) for x in S],
            'sharedWeightCandidateCount':len(candidates),'sharedWeightVerifiedCandidate':trial}
