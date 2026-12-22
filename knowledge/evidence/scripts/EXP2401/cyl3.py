from fractions import Fraction as Q
from triple import polyadd,scale,mult,nroots,sequence,value
from box import clip,into,minus,plus,project,signed_root,square,times

def div(a,b):
    assert b[0]*b[1]>0
    z=[x/y for x in a for y in b]
    return min(z),max(z)

def i_poly(f,t):
    r=(Q(0),Q(0))
    for q in reversed(f):
        r=plus(times(r,t),(q,q))
    return r

def triple_test(R,rho,k,L,H,R0,M,N,X):
    x,y,z=X
    sy=1 if y[0]>0 else -1 if y[1]<0 else 0
    u=plus((R,R),x)
    if not sy or u[0]<=0:return dict(status='one transverse half not established')
    reach=div(times(y,(sy,sy)),u)
    D=[Q(1),Q(0),Q(1)]
    Xn=[R,Q(0),-R]
    Yn=[Q(0),2*sy*R]
    DD=mult(D,D)
    Rad=polyadd(scale(D,rho),scale(Xn,k))
    Lat=polyadd(scale(D,M),Yn)
    den=2*(H-N)
    rem=polyadd(polyadd(mult(Rad,Rad),scale(DD,R0*R0+L*L-M*M+H*H-N*N),-1),
                scale(mult(Yn,D),2*(L-M)),-1)
    if den:
        M0=polyadd(rem,scale(DD,N*den))
        M1=scale(mult(Lat,D),den)
        poly=polyadd(polyadd(mult(M0,M0),mult(M1,M1)),scale(mult(DD,DD),(R0*den)**2),-1)
    else:
        poly=rem
    if not poly:
        return dict(status='identically zero restriction',sameAxialCentre=not den)
    def guard(t):
        a=square(t)
        d=plus((Q(1),Q(1)),a)
        X0=div(times((R,R),minus((Q(1),Q(1)),a)),d)
        Y0=div(times((2*sy*R,2*sy*R),t),d)
        Rad0=plus((rho,rho),times((k,k),X0))
        if clip(X0,x) is None or clip(Y0,y) is None or Rad0[1]<=0:
            return 'excluded'
        if den:
            dl=times((den,den),square(d))
            ZZ=[div(i_poly(rem,t),dl)]
        else:
            rad=minus((R0*R0,R0*R0),square(plus(Y0,(M,M))))
            ZZ=[minus(v,(N,N)) for k0 in (-1,1) if (v:=signed_root(rad,k0)) is not None]
        ZZ=[u0 for u0 in ZZ if clip(u0,z) is not None]
        if not ZZ:return 'excluded'
        if Rad0[0]>0 and into(X0,x) and into(Y0,y) and any(into(k1,z) for k1 in ZZ):
            return 'strict witness'
        return 'withheld'
    st=sequence(poly)
    rc=nroots(st,*reach)
    endpoints=[x for x in sorted(set(reach)) if not value(poly,x)]
    counts={k:0 for k in ('excluded','strict witness','withheld')}
    for p in endpoints:counts[guard((p,p))]+=1
    q=[(reach,rc,0)] if rc else []
    visits=0
    while q and visits<1023:
        (a,b),N0,d=q.pop()
        visits+=1
        state=guard((a,b))
        if state!='withheld' or d>=110:
            counts[state]+=N0
            continue
        m=(a+b)/2
        ca=nroots(st,a,m);cb=nroots(st,m,b)
        mid=not value(poly,m)
        assert ca+cb+mid==N0
        if mid:counts[guard((m,m))]+=1
        if ca:q.append(((a,m),ca,d+1))
        if cb:q.append(((m,b),cb,d+1))
    assert sum(counts.values())+sum(x[1] for x in q)==rc+len(endpoints)
    state='strict triple-support witness' if counts['strict witness'] else 'withheld' if q or counts['withheld'] else 'no triple-support point in closed cell'
    return dict(status=state,degree=len(poly)-1,rootCount=[rc,len(endpoints)],tested=counts,
                visited=visits,sameAxialCentre=not den)
