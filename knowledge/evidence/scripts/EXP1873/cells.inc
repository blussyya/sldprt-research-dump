from itertools import product

def boxcheck(P,ss,row,label,C):
    for i,s in enumerate(ss):
        if s['kind']!='CYLINDER':continue
        v=s['values']; O,A,X=[tuple(map(F,v[q])) for q in ('pvec','axis','x_axis')]
        a=dotf(A,A)
        if a==1 and dotf(X,X)==1 and dotf(A,X)==0:continue
        assert a>0
        z=dotf(tuple(p-o for p,o in zip(P,O)),A)
        M=1<<256
        u=isqrt(a.numerator*M*M//a.denominator)
        lo,hi=F(u,M),F(u+1,M)
        assert 0<lo and lo*lo<=a<hi*hi
        for role,(l,h) in (
            ('literalDot',(z,z)),
            ('affineParameter',(z/a,z/a)),
            ('signedDistance',tuple(sorted((z/lo,z/hi))))):
            for b in (1,-1):
                l1,h1=scl((l,h),b)
                for n,w in enumerate(row):
                    m,p=interval(w)
                    if l1==h1==F(w): verdict='exact'
                    elif m<l1<=h1<p or l1==h1 and float(l1)==w: verdict='rounds'
                    elif l1<=p and m<=h1: verdict='overlap'
                    else: verdict='excluded'
                    stem=label+' '+role+' '+verdict
                    C[stem]+=1
                    if n==2*i+1:C[stem+' ordered']+=1
                    if verdict!='excluded':yield [i,role,n,b,verdict]
