from pathlib import Path
import sys

S=Path(sys.argv[1])
p=S/'EXP2219/check.py'
src=p.read_text()
head,main=src.split('\nout=[]\n',1)
exec(compile(head,str(p),'exec'),globals())
old_assess=assess

def extrema(P,N,ineq,O,A,R,s):
    V=clip(P,N,ineq)
    if not V:return None
    scale=1+s*s
    def F(x):
        w=sub(x,O);z=dot(w,A)
        return dot(w,w)-z*z-(R+s*z)**2
    if min(R+s*dot(sub(x,O),A) for x in V)<=0:
        return False
    def quad(a,b):
        return dot(a,b)-scale*dot(a,A)*dot(b,A)
    def half_linear(x,d):
        return quad(sub(x,O),d)-R*s*dot(d,A)
    allowed=lambda x: all(l<=dot(v,x)<=h for v,l,h in ineq)
    Q1=[(x,'vertex') for x in V]
    for a,b in combinations(V,2):
        if not any(any(cross(v,N)) and dot(v,a)==dot(v,b) and dot(v,a) in (lo,hi) for v,lo,hi in ineq):
            continue
        d=sub(b,a)
        q=quad(d,d)
        if not q:continue
        t=-half_linear(a,d)/q
        if 0<t<1:
            x=add(a,mul(d,t))
            assert allowed(x) and dot(sub(x,P),N)==0 and half_linear(x,d)==0
            Q1.append((x,'segment stationary'))
    j=max(range(3),key=lambda i:abs(N[i]))
    i,k=[i for i in range(3) if i!=j]
    def basis(i):
        t=[Q(0)]*3;t[i]=Q(1);t[j]=-N[i]/N[j];return tuple(t)
    d,e=basis(i),basis(k)
    a,b,c=quad(d,d),quad(d,e),quad(e,e)
    det=a*c-b*b
    if det:
        x=V[0];u,v=-half_linear(x,d),-half_linear(x,e)
        t,w=(u*c-b*v)/det,(a*v-b*u)/det
        z=add(x,add(mul(d,t),mul(e,w)))
        assert dot(sub(z,P),N)==0 and half_linear(z,d)==half_linear(z,e)==0
        if allowed(z):Q1.append((z,'plane stationary'))
    lo,lclass=min(Q1,key=lambda p:F(p[0]))
    hi,hclass=max(Q1,key=lambda p:F(p[0]))
    l,h=F(lo),F(hi)
    assert all(l<=F(x)<=h for x in V)
    if l>0 or h<0:
        return dict(verdict='strict cone exclusion',signs=[(r>0)-(r<0) for r in (l,h)],extrema=[lclass,hclass],vertices=len(V))
    if l==0 or h==0:
        return dict(verdict='closed-cell boundary root',signs=[(r>0)-(r<0) for r in (l,h)],extrema=[lclass,hclass],vertices=len(V))
    assert l<0<h
    C=tuple(sum(v[i] for v in V)/len(V) for i in range(3))
    def strict(x):
        return all(l<dot(v,x)<h for v,l,h in ineq)
    if not strict(C):
        return dict(verdict='closed-cell root',signs=[-1,1],extrema=[lclass,hclass],vertices=len(V))
    for j in range(1,65):
        f=Q(1,1<<j)
        a,b=[add(mul(x,1-f),mul(C,f)) for x in (lo,hi)]
        if F(a)<0<F(b):
            assert strict(a) and strict(b)
            return dict(verdict='strict joint bracket',signs=[-1,1],extrema=[lclass,hclass],vertices=len(V),interiorShiftPower=j)
    return dict(verdict='closed-cell root',signs=[-1,1],extrema=[lclass,hclass],vertices=len(V))

def assess(P,N,ineq,O,A,R,s):
    old=old_assess(P,N,ineq,O,A,R,s)
    hard=extrema(P,N,ineq,O,A,R,s)
    if hard is None:
        assert old=='linear exclusion'
        return dict(verdict=old)
    if hard is False:
        assert old=='radius guard'
        return dict(verdict=old)
    assert old!='strict joint bracket' or hard['verdict']==old
    return hard

axes=[tuple(Q(i==j) for i in range(3)) for j in range(3)]
P=(Q(0),)*3
N=axes[2]
checks=(
    ([(-2,2),(-2,2),(-1,1)],'strict joint bracket','plane stationary'),
    ([(2,3),(2,3),(-1,1)],'strict cone exclusion','vertex'),
    ([(1,2),(-1,1),(-1,1)],'closed-cell boundary root','segment stationary'),
)
for intervals,status,loc in checks:
    constraints=[(axis,Q(a),Q(b)) for axis,(a,b) in zip(axes,intervals)]
    C=assess(P,N,constraints,P,N,Q(1),Q(1,4))
    assert C['verdict']==status and C['extrema'][0]==loc

main=main.replace("assert assess(P,N,I,O,A,R,ss/cc)=='strict joint bracket'","assert assess(P,N,I,O,A,R,ss/cc)['verdict']=='strict joint bracket'")
exec(compile('out=[]\n'+main,str(p),'exec'),globals())
