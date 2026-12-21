from itertools import product

def mul(a,b):
    p=[x*y for x,y in product(a,b)]
    return min(p),max(p)

def sub(a,b):
    return add(a,scl(b,-1))

def idot(a,b):
    r=(F(0),F(0))
    for x,y in zip(a,b):
        r=add(r,mul(x,y))
    return r

def anglebox(y,x):
    M=1<<192
    def expand(v):
        return F((v[0]*M).__floor__(),M),F((v[1]*M).__ceil__(),M)
    y,x=expand(y),expand(x)
    if x[0]<=0<=x[1] and y[0]<=0<=y[1]:
        return None
    if x[0]<0 and y[0]<=0<=y[1]:
        # Enclose both sides of the principal-angle seam.
        p=pi(64)[1]
        return -p,p
    a=[ratan(v,u,64) for u,v in product(x,y)]
    return min(r[0] for r in a),max(r[1] for r in a)

def boxcheck(P,ss,row,label,C):
    for i,s in enumerate(ss):
        k=s['kind']
        if k not in ('PLANE','CYLINDER'):continue
        v=s['values']
        O,A,X=[tuple(v[q]) for q in ('pvec','normal' if k=='PLANE' else 'axis','x_axis')]
        if dotf(tuple(map(F,A)),tuple(map(F,A)))==1 and dotf(tuple(map(F,X)),tuple(map(F,X)))==1 and dotf(tuple(map(F,A)),tuple(map(F,X)))==0:continue
        D=tuple(sub(interval(float(p)),interval(o)) for p,o in zip(P,O))
        A,X=[tuple(map(interval,z)) for z in (A,X)]
        Y=tuple(sub(mul(A[j-2],X[j-1]),mul(A[j-1],X[j-2])) for j in range(3))
        x,y,z=[idot(D,u) for u in (X,Y,A)]
        forms=[]
        if k=='PLANE':forms=[('planeU',0,1,0,x),('planeV',1,1,0,y)]
        else:
            forms=[('cylinderV',1,b,0,scl(z,b)) for b in (1,-1)]
            h=anglebox(y,x)
            if h is None:C[label+' angular refused']+=1
            else:
                for b,t in product((1,-1),(-2,-1,0,1,2)):
                    forms.append(('cylinderU',0,b,t,add(scl(h,b),scl(pi(64),2*t))))
        for role,j,b,t,(lo,hi) in forms:
            for n,w in enumerate(row):
                a,e=interval(w)
                verdict='overlap' if lo<=e and a<=hi else 'excluded'
                stem=label+' '+role+' '+verdict
                C[stem]+=1
                if n==2*i+j:C[stem+' ordered']+=1
                if verdict=='overlap':yield [i,role,n,b,t]
