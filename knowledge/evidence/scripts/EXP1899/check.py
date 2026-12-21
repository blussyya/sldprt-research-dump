from fractions import Fraction as Q
from pathlib import Path
from math import comb
from collections import Counter
import json,lzma,sys

p=Path(sys.argv[1]);s=p.read_text().split('\nframes=',1)[0]
lib={};exec(compile(s,str(p),'exec'),lib)
side,derive,exponent=[lib[k] for k in ('side','derive','exponent')]

def norm(a):
    H,D,DD=a
    w,d,dd=H[3],D[3],DD[3]
    assert w>0
    return [tuple(x/w for x in H[:3]),
            tuple((h*w-x*d)/(w*w) for x,h in zip(H[:3],D[:3])),
            tuple((j*w*w-x*w*dd-2*h*w*d+2*x*d*d)/(w**3) for x,h,j in zip(H[:3],D[:3],DD[:3]))]

def profile(grid,k,p,t):
    out=[]
    for v in grid:
        a,b,c=v,k,p
        row=[]
        for order in range(3):
            row.append(side(a,b,c,t) if c>=0 else (Q(0),)*4)
            if c>0:a,b,c=derive(a,b,c)
            else:c=-1
        out.append(row)
    return [tuple(t)for t in zip(*out)]

def numerator(H,D,DD,order):
    w,d,dd=H[3],D[3],DD[3]
    assert w>0
    return ([H[:3],tuple(h*w-x*d for x,h in zip(H[:3],D[:3])),
             tuple(j*w*w-x*w*dd-2*h*w*d+2*x*d*d for x,h,j in zip(H[:3],D[:3],DD[:3]))][order],w**(order+1))

def bernstein(values):
    degree=len(values)-1
    matrix=[]
    for i,v in enumerate(values,1):
        u=Q(i,degree+2)
        matrix.append([comb(degree,k)*u**k*(1-u)**(degree-k) for k in range(degree+1)]+[v])
    for i in range(degree+1):
        j=next(j for j in range(i,degree+1) if matrix[j][i])
        matrix[i],matrix[j]=matrix[j],matrix[i]
        d=matrix[i][i]
        matrix[i]=[v/d for v in matrix[i]]
        for j,r in enumerate(matrix):
            if j!=i:
                c=r[i]
                matrix[j]=[v-c*w for v,w in zip(r,matrix[i])]
    return tuple(r[-1] for r in matrix)

def uniform(L,R,k,p,a,b,d):
    count=2*(d+1)*p+1
    coords=[]
    for i in range(1,count+1):
        t=a+(b-a)*Q(i,count+1)
        (x,u),(y,v)=[numerator(*(side(q,k,p,t) for q in Z),d) for Z in (L,R)]
        coords.append(tuple(s*v-t*u for s,t in zip(x,y)))
    for j,xx in enumerate(zip(*coords)):
        coefficients=bernstein(xx)
        if all(q>0 for q in coefficients):return [j,1]
        if all(q<0 for q in coefficients):return [j,-1]
    return None

def proof(L,R,k,p,n,lo,hi):
    equal=[L[i]==R[i] for i in range(3)]
    algebraic=[all(equal[:i+1]) for i in range(3)]
    checks=Counter(); cells=[]
    for j in range(p,n):
        a,b=max(k[j],lo),min(k[j+1],hi)
        if not a<b:continue
        cells.append((j,a,b))
    assert cells and cells[0][1]==lo and cells[-1][2]==hi
    for d in range(3):
        if algebraic[d]:
            checks[str(d)+' exact coefficient identity cells']=len(cells)
            continue
        # Cross multiplication of two denominators W^(d+1) has degree at most 2(d+1)p.
        ncheck=2*(d+1)*p+1
        for j,a,b in cells:
            for q in range(1,ncheck+1):
                t=a+(b-a)*Q(q,ncheck+1)
                E=[norm([side(v,k,p,t) for v in z])[d] for z in (L,R)]
                distance=sum((x-y)**2 for x,y in zip(*E))
                if distance:
                    checks[str(d)+' unequal cells']+=1
                    checks.setdefault(str(d)+' first witness cell and difference norm power-bin', [j,exponent(distance)])
                    if len(cells)<=8 and (cert:=uniform(L,R,k,p,a,b,d)) is not None:
                        checks.setdefault(str(d)+' whole-cell nonzero component signs',[]).append([j,*cert])
                    break
            else:
                checks[str(d)+' exact polynomial root-count identity cells']+=1
    return {'cells':len(cells),'homogeneousProfilesEqualByDerivativeOrder':equal,'checks':dict(checks)}

frames=json.load(sys.stdin)
baseline={ (f['h'],f['stream'],f['frame']):f for v in lzma.open(sys.argv[2]) for f in json.loads(v)}
targets={}
for path in sys.argv[3:5]:
    for row in json.load(lzma.open(path))['rows']:
        h,config,i,j,x,code,b,ns,a,_,closed,why,clamp=row
        if why=='periodicRefusal':
            targets[h,i,j,b]=(x,code,ns)
out=[]
for f in frames:
    if not f["associations"]:continue
    k=tuple(f[q] for q in ('h','stream','frame'))
    base=baseline[k]
    assert (f['streamDigest'],f['expandedDigest'])==(base['streamDigest'],base['expandedDigest'])
    for s in f['associations']:
        t=targets[(*k,s['surface'])]
        assert [f['expandedDigest'],f['code'],s['nurbs']]==list(t)
        audit=s.pop('periodicAudit')
        old=next(b for b in base['associations'] if b['surface']==s['surface'])
        assert old==s
        A=s['axes']; nu,nv=[a['nc'] for a in A]; deg=[a['p'] for a in A]
        K=[list(map(Q,k)) for k in audit['knots']]
        D=[(k[p],k[n]) for k,p,n in zip(K,deg,(nu,nv))]
        [axis]=[i for i,a in enumerate(A) if a['periodic']]
        other=1-axis
        assert not A[other]['periodic']
        m='uv'[axis]; n='uv'[other]; d=s['dim']
        flat=[tuple(map(Q,audit['controls'][i:i+d]))+(() if s['rat'] else (Q(1),)) for i in range(0,len(audit['controls']),d)]
        grid=([[flat[u*nv+v] for u in range(nu)]for v in range(nv)] if axis==0 else [flat[u*nv:(u+1)*nv]for u in range(nu)])
        assert len(grid)==A[other]['nc'] and all(len(v)==A[axis]['nc'] for v in grid)
        seen={}; result={}
        for name in ('canonical','original','extended'):
            lr,xy=(D[axis],D[other]) if name=='canonical' else tuple(tuple(map(Q,audit['interval'][name+'_'+q+'int'])) for q in (m,n))
            assert D[axis][0]<=lr[0]<lr[1]<=D[axis][1]
            lo,hi=max(D[other][0],xy[0]),min(D[other][1],xy[1])
            assert lo<hi
            cache=(lr,(lo,hi))
            if cache not in seen:
                L,R=[profile(grid,K[axis],deg[axis],t) for t in lr]
                seen[cache]=proof(L,R,K[other],deg[other],A[other]['nc'],lo,hi)
            result[name]=seen[cache]
        out.append({'scope':[*k,f['code'],f['config'],f['expandedDigest'],f['streamDigest']],
          'nodes':[s[i]for i in ('surface','nurbs','data','face')],'axis':m,'rational':s['rat'],
          'degree':deg,'caseBoundsEqual':len(seen)==1,'results':result})
assert len(out) in (1,3)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
