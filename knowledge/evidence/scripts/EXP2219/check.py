from pathlib import Path
from itertools import combinations
import json,sys
S=Path(sys.argv[1]);p=S/'EXP2106/check.py'
src=p.read_text();exec(compile(src[:src.index('# Fixed synthetic')],str(p),'exec'))
prior=json.load(open(S/'EXP2106/final.json'))
want={(r['h'],r['stream'],r['frame'],r['curve'],j) for r in prior['rows'] for j,x in enumerate(r.get('rows',[]))
      if x.get('ownsCoarseWord') and x.get('interiorJointBracket') and ['end','L'] in x.get('limitEcho',[])}
assert len(want)==8
def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def clip(P,N,ineq):
    m=max(range(3),key=lambda i:abs(N[i]));i,j=[k for k in range(3) if k!=m]
    w=dot(P,N)/N[m]
    L=[(v[i]-v[m]*N[i]/N[m],v[j]-v[m]*N[j]/N[m],a-v[m]*w,b-v[m]*w)for v,a,b in ineq]
    E=[(x,y,v) for x,y,l,h in L for v in (l,h)];out=set()
    for (a,b,c),(d,e,f) in combinations(E,2):
        det=a*e-b*d
        if not det:continue
        y=(a*f-c*d)/det;x=(c*e-b*f)/det
        if all(l<=u*x+v*y<=h for u,v,l,h in L):
            X=[None]*3;X[i]=x;X[j]=y;X[m]=w-(N[i]*x+N[j]*y)/N[m]
            assert dot(N,sub(X,P))==0 and all(l<=dot(v,X)<=h for v,l,h in ineq)
            out.add(tuple(X))
    return sorted(out)
def assess(P,N,ineq,O,A,R,s):
    V=clip(P,N,ineq)
    if not V:return 'linear exclusion'
    def F(x):
        w=sub(x,O);z=dot(w,A)
        return dot(w,w)-z*z-(R+s*z)**2
    if min(R+s*dot(sub(x,O),A) for x in V)<=0:return 'radius guard'
    lo=min(V,key=F);hi=max(V,key=F)
    C=tuple(sum(v[i] for v in V)/len(V) for i in range(3))
    X=[mul(add(mul(x,255),C),Q(1,256)) for x in (lo,hi)]
    if F(X[0])<0<F(X[1]) and all(all(l<dot(v,x)<h for v,l,h in ineq) for x in X):
        return 'strict joint bracket'
    return 'unresolved'
out=[]
for r in json.load(sys.stdin):
 for b in r['list']:
    for j in range(len(bits(b['xyz']))//3):
        k=(r['h'],r['stream'],r['frame'],b['curve'],j)
        if k not in want:continue
        want.remove(k)
        xyz=bits(b['xyz'])[j*3:j*3+3];uv=bits(b['uv'])[j*4:j*4+4]
        P,N,U=[vals(b['plane'][f]) for f in ('O','N','U')]
        O,A=[vals(b['cone'][f]) for f in ('O','A')]
        R,=vals(b['cone']['R']);ss,=vals(b['cone']['sin']);cc,=vals(b['cone']['cos'])
        assert dot(A,A)==1 and cc>0 and ss
        V=cross(N,U); basis=[tuple(Q(int(k==i))for k in range(3)) for i in range(3)]
        I=[(v,*cell(x))for v,x in zip(basis,xyz)]
        assert assess(P,N,I,O,A,R,ss/cc)=='strict joint bracket'
        def constraint(v,o,m):
            q=cell(uv[m])
            if q is None:return None
            t=dot(v,o);return (v,q[0]+t,q[1]+t)
        def test(*x):
            return 'unavailable cell' if any(y is None for y in x) else assess(P,N,I+list(x),O,A,R,ss/cc)
        p=constraint(U,P,0);q=constraint(V,P,1)
        tests={'plane U0':test(p),'plane V1':test(q),'plane ordered pair':test(p,q),
               'plane swapped pair':test(constraint(U,P,1),constraint(V,P,0))}
        for slot in (2,3):
            for s in (-1,1):
                key=f'cone axial slot {slot} sign {s}'
                a=constraint(mul(A,s),O,slot)
                tests[key]=test(a);tests['plane pair plus '+key]=test(p,q,a)
                tests["plane U0 plus "+key]=test(p,a);tests["plane V1 plus "+key]=test(q,a)
        offsets=[b['valueAt']+32*j+8*i for i in range(4)]
        mask=[any(a<=x and x+8<=z for a,z in b['coarse']) for x in offsets]
        assert any(mask)
        out.append(dict(key=k,offsets=offsets,coarse=mask,unitPlane=dot(U,U)==dot(N,N)==1 and dot(U,N)==0,tests=tests))
assert not want and len(out)==8
print(json.dumps(sorted(out,key=lambda r:r['key']),sort_keys=True,separators=(',',':')))
