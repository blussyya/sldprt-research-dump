from pathlib import Path
import json,lzma,sys
S=Path(sys.argv[1]);p=S/'EXP2137/check.py'
exec(compile(p.read_text().split('prior=json.loads',1)[0],str(p),'exec'),globals())
prev=[r for r in json.loads(lzma.open(S/'EXP2138/proof.json.xz').read())['results']
      if r['status']=='frameRefused' and r['key'][0].startswith('51faa77c') and r['key'][2]==262]
assert len(prev)==1
p=prev[0];h,face,edge,fin=p['key']
source=[f for f in json.load(sys.stdin) if f['h']==h and f['expanded']==p['frame']]
assert len(source)==1
q,=[q for q in source[0]['rings'] if (q['face'],q['edge'],q['fin'],q['peer'])==(face,edge,fin,p['peer'])]
C=q['geom'];T=q['peerGeom']
A,N,X=map(words,(C['axis'],T['axis'],T['x_axis']))
Y=cross(N,X)
D=sub(words(T['pvec']),words(C['pvec']))
r,=words(C['radius']);s,=words(C['sin_half_angle']);c,=words(C['cos_half_angle']);R,=words(T['radius'])
assert c>0 and R>0 and dot(A,A)==1 and dot(N,N)>0 and dot(X,X)>0 and dot(N,X)==0 and any(cross(A,N))
assert not any(dot(Y,v) for v in (D,N,X,A))
assert dot(Y,Y)!=1
assert F(1,4)<dot(X,X)<4
t0=r*c+s*dot(D,A)
tx=s*dot(X,A)*R
tz=s*dot(N,A)
def perp(a,b):return c*c*(dot(a,b)-dot(A,a)*dot(A,b))
a=perp(N,N)-tz*tz
assert a<0
b0=2*(perp(D,N)-t0*tz)
bx=2*(R*perp(X,N)-tx*tz)
d0=perp(D,D)-t0*t0
dx=2*(R*perp(D,X)-t0*tx)
dxx=R*R*perp(X,X)-tx*tx
Z=[[(F(49,100000)),F(51,100000)],[F(549,100000),F(551,100000)]]
out={}
for model in ('rawAffine','axisLine'):
    k2=F(1) if model=='rawAffine' else 1/dot(X,X)
    k_bound=F(1) if model=='rawAffine' else F(2)
    yy=R*R*perp(Y,Y) if model=='rawAffine' else R*R*c*c
    d_c2=k2*dxx-yy
    def poly(z):
        return a*z*z+b0*z+d0+yy
    def bounds(z):
        f=poly(z);e=abs(k_bound*(bx*z+dx))+abs(d_c2)
        return [f-e,f+e]
    bp=[bounds(z) for zs in Z for z in zs]
    assert bp[0][1]<0<bp[1][0] and bp[2][0]>0>bp[3][1]
    assert Z[0][1]<Z[1][0]
    radius_bounds=[]
    for zs in Z:
        nn=[t0+tz*z for z in zs]
        err=k_bound*abs(tx)
        radius_bounds.append([min(nn)-err,max(nn)+err])
    assert radius_bounds[0][0]>0>radius_bounds[1][1]
    # At cos=0 direct substitution uses only rational dot products.
    y_scale2=F(1) if model=="rawAffine" else 1/dot(Y,Y)
    yy2=R*R*perp(Y,Y)*y_scale2
    assert yy2==yy
    for zs in Z:
     for z in zs:
        w=add(D,scale(N,z))
        assert perp(w,w)-(r*c+s*dot(w,A))**2+yy2==poly(z)
    out[model]=dict(completePositiveComponents=1,completeNegativeComponents=1,
        disjointBracketsMetres=[[str(z) for z in t] for t in Z],
        discriminantPositive=True,savedPeerTransverseNormDiffersAtCosZero=dot(Y,Y)!=1,
        exponentBinsOnBracketSigns=[[to_bin(min(abs(x),abs(y))),to_bin(max(abs(x),abs(y)))] for x,y in bp])
# Cos=0 raw points on either sheet have a different squared cylinder radius
# from the axis-line carrier. This difference has no z dependence.
delta=R*R*(dot(Y,Y)-1)
assert delta!=0
print(json.dumps(dict(key=p['key'],expanded=p['frame'],peer=p['peer'],code=p['code'],
    model=out,distinctSupportsAtRawCosZeroSquaredRadialResidualBinMetresSquared=to_bin(abs(delta)),
    distinctSupportsAtRawCosZeroSquaredRadialResidualSign=1 if delta>0 else -1),sort_keys=True,separators=(',',':')))
