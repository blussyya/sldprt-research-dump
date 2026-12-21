"""Check endpoint incidence independently of the p-curve parameter convention."""
from collections import Counter
from pathlib import Path
import json,sys

p=Path(sys.argv[1])/'EXP1791/check.py'
s=p.read_text()
ns={}
exec(compile(s[:s.index('def test(')],str(p),'exec'),ns)
exact,dot,cross,minus,sgn,torus,torus_bin=[ns[n] for n in ('exact','dot','cross','minus','sgn','torus','torus_distance_bin')]
def predicates(point,shape,kind):
    if point is None:return None
    o=shape['centre'] if kind=='TORUS' else shape['pvec']
    A=shape['axis']; X=shape['x_axis']; Y=cross(A,X)
    W=minus(exact(point),o)
    orthogonal=dot(A,A)==dot(X,X)==1 and dot(A,X)==0
    det=dot(X,cross(Y,A)); assert det>0
    u=dot(W,cross(Y,A))/det; v=dot(X,cross(W,A))/det; z=dot(X,cross(Y,W))/det
    P=u*u+v*v
    if orthogonal:assert z==dot(W,A) and P+z*z==dot(W,W)
    if kind=='TORUS':
        R,r=shape['major_radius'][0],shape['minor_radius'][0]
        assert R>r>0
        result=[torus(P,z*z,R,r)]
        eps=torus_bin(P,z*z,R,r) if orthogonal and result[0] else None
    elif kind=='CYLINDER':
        R=shape['radius'][0]
        assert R>0
        result=[sgn(P-R*R)];eps=None
    else:
        R=shape['radius'][0]; s=shape['sin_half_angle'][0]; c=shape['cos_half_angle'][0]
        assert c and R>=0
        result=[sgn(P-(R+k*z*s/c)**2) for k in [1,-1]]
        eps=None
    return dict(exactOrthogonalUnitFrame=orthogonal,literalFrameSigns=result,torusDistanceBinMetres=eps)
A=json.load(sys.stdin); B=json.load(open(sys.argv[2])); C=Counter(); rows=[]
for a,b in zip(A,B,strict=True):
    for f in a['finsWithAlternative']:
        q=f[-1]; data=q.pop('analyticPayload')
        if not data:continue
        k=data['kind']; shape={n:exact(v) for n,v in data['words'].items()}
        m={}
        for which in ['sourceTrim','sourceFIN']:
            sub=[predicates(p,shape,k) for p in data[which]]
            m[which]=sub
            for z in sub:
                if z:
                    cls=('exactUnit' if z['exactOrthogonalUnitFrame'] else 'literalOther')
                    C[k,which,cls,tuple(z['literalFrameSigns'])]+=1
                else:C[k,which,'missing',()]+=1
        rows.append(dict(h=a['h'],body=a['body'],edge=f[0],fin=f[1],trim=f[2],support=data['surface'],kind=k,obs=m))
    assert a==b
assert len(rows)==34
print(json.dumps(dict(rows=rows,census=[[k,s,f,v,n] for (k,s,f,v),n in sorted(C.items())]),separators=(',',':'),sort_keys=True))

