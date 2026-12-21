from pathlib import Path
import sys,json
s=Path(sys.argv[1]).read_text()
exec(s[:s.index('def examine')])
records=json.load(sys.stdin)
assert len(records)==12
h=records[0]['h']
inventory=json.loads(Path(sys.argv[2]).read_text())
assert all(h!=z['fileSHA256'] for k in ['solids','sheets','additionalSourceCases'] for z in inventory[k])
rows=[]
def bin(v):
    if v==0:return None
    n,d=abs(v.numerator),v.denominator
    k=n.bit_length()-d.bit_length()
    if abs(v)<F(2)**k:k-=1
    return k
for r in records:
 if r['edge'] not in (50,56):continue
 assert r['h']==h and r['group']=='original' and r['status']=='bound 3D B_CURVE' and r['depth']==0 and r['params'] is None
 assert r['topology']=='two distinct vertices' and {x['type'] for x in r['fs']}=={'CONE','PLANE'}
 a=next(x for x in r['fs'] if x['type']=='PLANE')
 N,O=vr(a['signature']['a']),vr(a['signature']['p'])
 assert dot(N,N)>0
 c=r['c']; n=c['nc']; d=c['degree']; j=c['dim']
 assert d==2 and not c['periodic'] and not c['closed'] and j==(4 if c['rat'] else 3)
 K=[F(v) for v,m in zip(c['knots'],c['mult']) for _ in range(m)]
 C=[vr(c['xyz'][i:i+j]) for i in range(0,n*j,j)]
 if j==3:C=[q+[F(1)] for q in C]
 assert len(K)==n+d+1 and K==sorted(K) and len(C)==n and all(x[3]>0 for x in C)
 assert K[:d+1]==[K[d]]*(d+1) and K[-d-1:]==[K[n]]*(d+1) and K[d]<K[n]
 P=[project(C[0]),project(C[-1])]
 if not r['sense']:P.reverse()
 assert P==list(map(vr,r['vr']))
 def plane(q):
    return dot(sub(q[:3],sc(O,q[3])),N)
 residual=[plane(q+[F(1)]) for q in P]
 cells=[]
 for k in range(d,n):
    lo,hi=K[k:k+2]
    if lo==hi:continue
    Q=bezier(lo,hi,k,d,K,C)
    B=[plane(q) for q in Q]
    X=[plane(de_boor(lo+(hi-lo)*t,k,d,K,C)) for t in [F(0),F(1,2),F(1)]]
    assert B==[X[0],2*X[1]-(X[0]+X[2])/2,X[2]]
    assert all(z>0 for z in B) or all(z<0 for z in B)
    assert all(q[3]>0 for q in Q)
    off=next((t,q) for t in [F(0),F(1,2),F(1)] if plane(q:=de_boor(lo+(hi-lo)*t,k,d,K,C)))
    t,q=off; w=plane(q); dist=bin(w*w/(q[3]*q[3]*dot(N,N)))
    ratios=[abs(z)/a[3] for z,a in zip(B,Q)]
    lower=bin(min(ratios)**2/dot(N,N))//2
    upper=bin(max(ratios)**2/dot(N,N))//2+1
    assert F(2)**(2*lower)<=min(ratios)**2/dot(N,N)
    assert max(ratios)**2/dot(N,N)<F(2)**(2*upper)
    cells.append(dict(k=k,wholeDistanceMetresPower=[lower,upper],bernsteinSigns=[(z>0)-(z<0) for z in B],witnessT=str(t),distanceMetresPower=[dist//2,dist//2+1]))
 rows.append(dict(edge=r['edge'],basis=r['basis'],peerPlane=a['surface'],planeFace=a['face'],rational=c['rat'],
  endpointPlaneSigns=[(z>0)-(z<0) for z in residual],cells=cells))
assert len(rows)==2
print(json.dumps(dict(h=h,config=records[0]['config'],code=records[0]['code'],rows=rows),separators=(',',':')))
