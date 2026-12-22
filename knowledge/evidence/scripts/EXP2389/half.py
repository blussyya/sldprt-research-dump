from fractions import Fraction as Q
from box import bounds

def rational_quotient(n,d):
    assert d[0]>0
    v=[a/b for a in n for b in d]
    return min(v),max(v)

def sign(a):
    return (a>0)-(a<0)

def P(F,u):
    a,b,c=F
    return a+b*u+c*u*u

def roots(F):
    a,b,c=F
    if not c:
        if not b:
            return [] if a else None
        z=-a/b
        return [(z,z,True)] if z>0 else []
    d=b*b-4*a*c
    if d<0:return []
    v=bounds(d)
    out=[]
    for s in (-1,1):
        p,q=sorted((-b+s*v[0],-b+s*v[1]))
        p,q=sorted((p/(2*c),q/(2*c)))
        if p<=0<q:return None
        if p>0:out.append((p,q,bool(d)))
    return sorted(set(out))

def interval_index(A,rs):
    for i in range(len(rs)+1):
        if (i==0 or A[0]>rs[i-1][1]) and (i==len(rs) or A[1]<rs[i][0]):
            return i
    return None

def connected(R,B,b,K,L,boxes,states):
    if any(s['state']!='strict witness' for s in states):
        return {'verdict':'no two strict point witnesses'}
    sy=[sign(Y[0]) if sign(Y[0])==sign(Y[1]) else None for X,Y,Z in boxes]
    if sy[0]!=sy[1] or not sy[0]:
        return {'verdict':'mixed transverse halves'}
    side=sy[0]
    r=B+b*K
    F=[(r+b*R-s*L,-s*side*2*R,r-b*R-s*L) for s in (1,-1)]
    F.append((r+b*R, Q(0), r-b*R))
    xx=[roots(f) for f in F]
    if None in xx:return {'verdict':'radical root withheld'}
    rr=sorted((p,q,i,s) for i,u in enumerate(xx) for p,q,s in u)
    if any(p>=z for (_,p,_,_),(z,*_) in zip(rr,rr[1:])):
        return {'verdict':'overlapping radical boundaries'}
    mid=[rr[0][0]/2 if rr else Q(1)]
    mid.extend((z+y)/2 for (_,z,_,_),(y,*_) in zip(rr,rr[1:]))
    if rr:mid.append(rr[-1][1]+1)
    signs=[sign(P(F[0],x)*P(F[1],x)) for x in mid]
    positive_nappe=[sign(P(F[2],x)) for x in mid]
    assert 0 not in signs and 0 not in positive_nappe
    uu=[]
    for X,Y,Z in boxes:
        adjusted=tuple(sorted((side*Y[0],side*Y[1])))
        denom=R+X[0],R+X[1]
        if denom[0]<=0:return {'verdict':'half-circle parameter guard'}
        uu.append(rational_quotient(adjusted,denom))
    indexes=[interval_index(A,rr) for A in uu]
    if None in indexes:return {'verdict':'endpoint cells touch a radical boundary'}
    assert all(signs[i]>0 and positive_nappe[i]>0 for i in indexes)
    result=dict(transverseHalf=side,finiteIntervalSigns=signs,nappeSigns=positive_nappe,
                rootsByFactor=[v[2] for v in rr], endIntervals=indexes,
                wholeHalfPositiveConeRadius=r>abs(b*R))
    if indexes[0]!=indexes[1]:
        return {'verdict':'distinct positive intervals in tested half',**result}
    i=indexes[0]
    b0,b1=[{p[1] for p in st['branchControls'] if len(p)==2 and p[0]==side} for st in states]
    assert b0 and b1
    overlap=uu[0][0]<=uu[1][1] and uu[1][0]<=uu[0][1]
    if b0&b1 and not overlap:
        return {'verdict':'simple arc in one axial branch',**result}
    if any(x*y==-1 for x in b0 for y in b1):
        for j in (i-1,i):
            if 0<=j<len(rr) and rr[j][2]!=2 and rr[j][3] and positive_nappe[j]==positive_nappe[j+1]==1:
                return {'verdict':'simple arc through one radical join',**result, 'joinOrdinal':j}
    return {'verdict':'no chosen finite connection',**result}
