def d_range(V,C):
    Z=[sqband(p[0]-c[1],p[1]-c[0]) for p,c in zip(V,C)]
    return sum(x for x,y in Z),sum(y for x,y in Z)

def joint_radius(W,C,B):
    L=[d_range(V,C) for V in W.values()]
    a,b=sqband(*B)
    return max(a,*(x for x,y in L)),min(b,*(y for x,y in L))

def qualify_center(R,W,C,B):
    A=joint_radius(W,C,B)
    if A[0]>A[1]:return 'closedCentreAndRadiusCellsExclude',0
    pending=[(C,0)];checked=0;withheld=0
    while pending:
        C,k=pending.pop();checked+=1
        l,h=joint_radius(W,C,B)
        if l>h:continue
        p=tuple((a+b)/2 for a,b in C)
        l,h=joint_radius(W,[(x,x) for x in p],B)
        if l<h and all(a<x<b for (a,b),x in zip(C,p)):
            return 'fixedCommonInteriorCentreFound',checked
        if k==12:
            withheld+=1;continue
        j=max(range(2),key=lambda i:C[i][1]-C[i][0])
        a,b=C[j]
        if a==b:
            withheld+=1;continue
        m=(a+b)/2
        pending.extend((C[:j]+[v]+C[j+1:],k+1) for v in ((a,m),(m,b)))
    return ('centreSubdivisionWithheld' if withheld else 'closedCentreAndRadiusCellsExclude'),checked
