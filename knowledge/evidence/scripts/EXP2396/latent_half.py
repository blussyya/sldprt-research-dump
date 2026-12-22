from fractions import Fraction as Q

def div(a,b):
    assert b[0]*b[1]>0
    w=[x/y for x in a for y in b]
    return min(w),max(w)

def branch_result(rr,base,b,K,L,y_signs,z_signs,pairs,ops):
    plus,minus,times,square,root,sg=ops
    if y_signs[0]!=y_signs[1]:
        return {'verdict':'different transverse halves'}
    sy=y_signs[0]
    R=root((rr,rr),1)
    slope_r=times((b,b),R)
    V0=base+b*K
    fc=[]
    for s in (1,-1,0):
        w=V0-s*L
        fc.append((plus((w,w),slope_r),times((-2*s*sy,-2*s*sy),R),minus((w,w),slope_r)))
    def roots(F):
        A,B,C=F
        if not sg(C):
            return None
        d=minus(square(B),times((4,4),times(A,C)))
        if d[1]<0:return []
        if d[0]<=0:return None
        x=root(d,1)
        values=[]
        for s in (-1,1):
            z=div(plus(times((-1,-1),B),times((s,s),x)),times((2,2),C))
            if z[1]<0:continue
            if z[0]<=0:return None
            values.append(z)
        return sorted(values)
    roots_by_factor=[roots(f) for f in fc]
    if None in roots_by_factor:
        return {'verdict':'radical bounds withheld'}
    rs=sorted((p,q,i) for i,rows in enumerate(roots_by_factor) for p,q in rows)
    if any(p>=z for (_,p,_),(z,*_) in zip(rs,rs[1:])):
        return {'verdict':'algebraic radical boundaries overlap'}
    mids=[rs[0][0]/2 if rs else Q(1)]
    mids.extend((a+b)/2 for (_,a,_),(b,*_) in zip(rs,rs[1:]))
    if rs:mids.append(rs[-1][1]+1)
    def eval_s(F,t):
        a,b,c=F
        return sg(plus(a,plus(times(b,(t,t)),times(c,(t*t,t*t)))))
    signs=[[eval_s(f,t) for f in fc] for t in mids]
    if any(0 in a for a in signs):
        return {'verdict':'algebraic finite interval sign withheld'}
    u=[]
    for z in pairs:
        x,y=z[2:]
        den=plus(R,(x,x))
        if den[0]<=0:return {'verdict':'algebraic half parameter denominator withheld'}
        u.append(div(times((sy,sy),y),den))
    def which(A):
        for i in range(len(rs)+1):
            if (i==0 or A[0]>rs[i-1][1]) and (i==len(rs) or A[1]<rs[i][0]):
                return i
        return None
    index=[which(t) for t in u]
    if None in index:return {'verdict':'compatible point cell touches a radical boundary'}
    assert all(signs[i][2]>0 and signs[i][0]*signs[i][1]>0 for i in index)
    proof=dict(transverseHalf=sy,finiteIntervalSigns=signs,rootFactors=[r[2] for r in rs],pointIntervals=index)
    if index[0]!=index[1]:
        return dict(verdict='different positive intervals in tested half',**proof)
    i=index[0]
    if z_signs[0]==z_signs[1] and (u[0][1]<u[1][0] or u[1][1]<u[0][0]):
        return dict(verdict='simple arc on one shared latent axial branch',**proof)
    if z_signs[0]!=z_signs[1]:
        for j in (i-1,i):
            if 0<=j<len(rs) and rs[j][2]!=2 and signs[j][2]==signs[j+1][2]==1:
                return dict(verdict='simple arc through a shared latent radical join',joinRank=j,**proof)
    return dict(verdict='no chosen finite connection',**proof)
