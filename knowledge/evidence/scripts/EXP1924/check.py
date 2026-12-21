from collections import Counter
from fractions import Fraction as Q
from math import comb
from pathlib import Path
import json,sys

root=Path(sys.argv[1])
p=root/'EXP1790/eval.py'
context={'__name__':'library'}
src=p.read_text().split('\nrows=json.load',1)[0]
exec(compile(src,str(p),'exec'),context)
shape,numbers,axis_for,boor,cox,evaluate,direct=[context[k]for k in ('shape','numbers','axis_for','boor','cox','evaluate','direct')]

def linear(u,v,t):return tuple((1-t)*x+t*y for x,y in zip(u,v))
def diff(u,v):return tuple(a-b for a,b in zip(u,v))
def scale(n,v):return tuple(n*x for x in v)
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def cart(h):assert h[-1]>0;return tuple(v/h[-1] for v in h[:-1])
def cross(x,y):return tuple(x[i-2]*y[i-1]-x[i-1]*y[i-2]for i in range(3))

def bernstein(data):
    d=len(data)-1
    rows=[]
    for i,h in enumerate(data):
        t=Q(i,d)
        rows.append([comb(d,j)*t**j*(1-t)**(d-j)for j in range(d+1)]+list(h))
    for i in range(d+1):
        j=next(j for j in range(i,d+1) if rows[j][i])
        rows[i],rows[j]=rows[j],rows[i]
        u=rows[i][i];rows[i]=[r/u for r in rows[i]]
        for j,row in enumerate(rows):
            if j!=i:
                u=row[i];rows[j]=[a-u*b for a,b in zip(row,rows[i])]
    return tuple(tuple(r[d+1:])for r in rows)

def evalbern(C,t):
    while len(C)>1:
        C=tuple(linear(a,b,t) for a,b in zip(C,C[1:]))
    return C[0]

def support(S,u,v):
    A,P=S
    (i,U),(j,V)=map(lambda ab:boor(*ab),zip(A,(u,v)))
    assert [(i,U),(j,V)]==[cox(a,t) for a,t in zip(A,(u,v))]
    n=A[1][1]
    return tuple(sum(x*y*P[a*n+b][k] for a,x in enumerate(U,i) for b,y in enumerate(V,j))for k in range(4))

def derivative(C,h,d):
    D=scale(Q(len(C)-1,d),diff(*((C[1],C[0]) if h==0 else (C[-1],C[-2]))))
    P=C[0] if h==0 else C[-1];w=P[3]
    assert w>0
    return tuple((x*w-y*D[3])/(w*w)for x,y in zip(D[:3],P[:3]))

def affine(C,left,right):
    d=len(C)-1
    for j in range(d+2):
        # Degree-elevate H to d+1 and multiply W by the linear candidate.
        a=Q(j,d+1);h=C[max(0,j-1)];i=C[min(j,d)]
        y=linear(i,h,a)
        wanted=tuple((1-a)*i[-1]*l+a*h[-1]*r for l,r in zip(left,right))
        if y[:3]!=wanted:return False
    return True

def packet(src):
    er,S=shape(src['grid']); assert er is None
    A,_=S
    T=axis_for(src['uv']); raw=numbers(src['uv']['c']);assert len(raw)==2*T[1]
    P=list(zip(raw[::2],raw[1::2],strict=True)); X=[numbers(p)[0] for p in src['par']]
    assert T[2][1]<=min(X)<max(X)<=T[2][T[1]]
    breaks=sorted({*X,*[t for t in T[2] if min(X)<t<max(X)]})
    assert all(T[2].count(t)==1 for t in breaks[1:-1])
    def uv(t):
        i,w=boor(T,t);assert (i,w)==cox(T,t)
        return tuple(sum(a*P[n][j] for n,a in enumerate(w,i))for j in range(2))
    pieces=[]
    for a,b in zip(breaks,breaks[1:]):
        uv0,uv1=uv(a),uv(b)
        points={Q(0),Q(1)}
        for j,(p,n,k,orig,ext) in enumerate(A):
            x,y=uv0[j],uv1[j]
            assert max(k[p],orig[0],ext[0])<=min(x,y)<=max(x,y)<=min(k[n],orig[1],ext[1])
            if x!=y:
                for t in set(k[p+1:n]):
                    if min(x,y)<=t<=max(x,y):
                        assert k.count(t)<=p
                        points.add((t-x)/(y-x))
        points=sorted(points)
        for l,r in zip(points,points[1:]):
            t0,t1=linear((a,),(b,),l)[0],linear((a,),(b,),r)[0]
            tD=t1-t0
            degree=sum(A[j][0] for j in range(2) if uv0[j]!=uv1[j]); assert degree>=1
            pars=[l+(r-l)*Q(j,degree)for j in range(degree+1)]
            H=[support(S,*linear(uv0,uv1,q))for q in pars]
            C=bernstein(H)
            # A separate interior value checks interpolation; the algebraic degree
            # bound comes from one fixed surface basis cell and affine UV.
            mid=l+(r-l)*Q(1,degree+2)
            check=linear(uv0,uv1,mid)
            assert evalbern(C,Q(1,degree+2))==support(S,*check)
            assert cart(evalbern(C,Q(1,degree+2)))==evaluate(S,*check,alternate=True)==direct(S,*check)
            start,end=cart(C[0]),cart(C[-1])
            aa=affine(C,start,end)
            u,v=derivative(C,0,tD),derivative(C,1,tD)
            pieces.append((t0,t1,C,start,end,u,v,aa,degree))
    assert len(pieces)>=2
    out=[]
    for l,r in zip(pieces,pieces[1:]):
        assert l[1]==r[0]
        u,v=l[6],r[5]
        valid=any(u) and any(v)
        out.append([l[4]==r[3],u==v,valid and not any(cross(u,v)) and dot(u,v)>0,l[7] and r[7] and u==v and l[4]==r[3]])
    pts=[pieces[0][3],pieces[-1][4]]
    if X[0]>X[1]:pts.reverse()
    return pieces,out,pts

rows=json.load(sys.stdin);prior=json.load(open(sys.argv[2])); expected=json.load(open(sys.argv[3]))
match=Counter();out=[]
for f,old in zip(rows,prior,strict=True):
    for e in f['finsWithAlternative']:
        z=e[-1];s=z.pop('geometrySource'); peer=z.pop('opposingRaw')
        if not s or f['h'][:8]!='3c4752f1' or (e[0],e[1]) not in ((602,597),(602,601),(705,671)):continue
        assert f['body']==2 and f['config']==0 and z['spBindsFace'] and not z['primary']
        pc,joins,pts=packet(s)
        saved=list(map(numbers,s['trim']));fin=list(map(numbers,s['fin']))
        prev=next(v for v in expected['rows'] if v['edge']==e[0] and v['fin']==e[1] and v['file']==f['h'])
        assert len(pc)==prev['nativeSplineCellPieces']
        eq=lambda v:[a==b for a,b in zip(pts,v)]
        assert eq(saved)==prev['trimXYZExact'] and eq(fin)==prev['ownedFinXYZExact']
        det={'scope':[f['h'],f['config'],f['body'],f['section']], 'edge':e[0],'fin':e[1],
             'trim':e[2],'support':s['surf'],'face':z['ownerFace'],'peerPoint':z['peer'],
             'degreeCounts':dict(Counter(v[-1] for v in pc)), 'cellAffineIdentities':[j for j,v in enumerate(pc)if v[-2]],
             'adjacentJoinChecks':joins,'savedXYZExact':eq(saved),'ownedFinXYZExact':eq(fin)}
        assert peer is not None
        ev={j:peer[j]for j in ('fin','face','curve','kind','surface')}
        if peer['kind']=='PLANE':
            O,A=map(numbers,(peer['O'],peer['A']));assert any(A)
            ev['opposingPlane']=[]
            for q in pc:
                values=[dot(diff(x[:3],scale(x[3],O)),A)for x in q[2]]
                sign=1 if all(a>0 for a in values) else -1 if all(a<0 for a in values) else None
                ev['opposingPlane'].append([not any(values),sign])
        if peer['kind']=='CYLINDER':
            O,A=map(numbers,(peer['O'],peer['A']));R=numbers(peer['R'])[0]
            ev['opposingCylinderExactlyUnitAxis']=dot(A,A)==1
            if dot(A,A)==1 and R>0:
                ev['opposingCylinder']=[]
                for q in pc:
                    C=q[2];n=len(C)-1
                    ds=[]
                    for i in range(2*n+1):
                        t=Q(i,2*n);H=evalbern(C,t);P=diff(H[:3],scale(H[-1],O))
                        ds.append((dot(P,P)-dot(P,A)**2-(R*H[-1])**2,))
                    vals=[t[0]for t in bernstein(ds)]
                    sign=1 if all(v>0 for v in vals) else -1 if all(v<0 for v in vals) else None
                    ev['opposingCylinder'].append([not any(vals),sign])
        if peer['kind']=='TORUS':
            O,A=map(numbers,(peer['O'],peer['A']));R,r=(numbers(peer[k])[0]for k in ('R','r'))
            ev['opposingRingTorusUnitAxis']=dot(A,A)==1 and R>r>0
            if ev['opposingRingTorusUnitAxis']:
                ev['opposingTorus']=[];ev['opposingTorusBoundaryZeros']=[]
                for q in pc:
                    C=q[2];n=len(C)-1
                    ds=[]
                    for i in range(4*n+1):
                        t=Q(i,4*n);H=evalbern(C,t);P=diff(H[:3],scale(H[-1],O));W=H[-1]
                        p2=dot(P,P);z=dot(P,A)
                        v=(p2+(R*R-r*r)*W*W)**2-4*R*R*W*W*(p2-z*z)
                        ds.append((v,))
                    vals=[t[0]for t in bernstein(ds)]
                    def sgn(x):return (x>0)-(x<0)
                    pos,neg=all(v>=0 for v in vals),all(v<=0 for v in vals)
                    # Positive Bernstein basis in the open interval makes a weak
                    # coefficient sign with one strict value sufficient there.
                    sign=1 if pos and any(vals) else -1 if neg and any(vals) else None
                    ev['opposingTorus'].append([not any(vals),sign,sgn(vals[0]),sgn(vals[-1])])
                    ev['opposingTorusBoundaryZeros'].append([vals[0]==0,vals[-1]==0])
        det['literalPeer']=ev
        out.append(det)
    assert f==old
assert len(out)==2
print(json.dumps({'rows':out},sort_keys=True,separators=(',',':')))
