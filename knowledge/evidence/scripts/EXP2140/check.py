from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
P=S/'EXP2137/check.py'
exec(compile(P.read_text().split('prior=json.loads',1)[0],str(P),'exec'),globals())
scope=json.loads(lzma.open(S/'EXP2138/proof.json.xz').read())
todo={tuple(r['key']):r for r in scope['results'] if r['status']=='notParallelPlane'}
assert len(todo)==2
data=json.load(sys.stdin)
out=[]
for f in data:
 for r in f.get('rings',[]):
  key=f['h'],r['face'],r['edge'],r['fin']
  if key not in todo:continue
  peer=todo.pop(key)
  assert peer['frame']==f['expanded'] and peer['peer']==r['peer']==[r['peer'][0],'PLANE']
  cn=r['geom']; pp=r['peerGeom'];circ=r['ring']
  O=words(cn['pvec']);A=words(cn['axis']); radius,=words(cn['radius']);c,=words(cn['cos_half_angle']);s,=words(cn['sin_half_angle'])
  Q=words(pp['pvec']);N=words(pp['normal']);old=words(circ['centre']);r0,=words(circ['radius']);X=words(circ['x_axis'])
  assert c>0 and s!=0 and dot(A,A)==1 and any(cross(A,N)) and dot(A,N)!=0
  h0=dot(sub(Q,O),N)/dot(A,N)
  S0=add(O,scale(A,h0))
  assert dot(sub(S0,Q),N)==0
  k=max(range(3),key=lambda j:abs(N[j])); j,l=[j for j in range(3)if j!=k]
  U=tuple(F(1) if i==j else -N[j]/N[k] if i==k else F(0)for i in range(3))
  V=tuple(F(1) if i==l else -N[l]/N[k] if i==k else F(0)for i in range(3))
  assert dot(U,N)==dot(V,N)==0 and any(cross(U,V))
  def e(u,v):
      return standard_cone(add(S0,add(scale(U,u),scale(V,v))),O,A,radius,c,s)
  a0,w0=e(0,0); aP,wP=e(1,0);aM,wM=e(-1,0);bP,zP=e(0,1);bM,zM=e(0,-1)
  g1=(aP-aM)/4;g2=(bP-bM)/4
  q1=(aP+aM)/2-a0;q2=(bP+bM)/2-a0
  q12=(e(1,1)[0]-a0-2*(g1+g2)-q1-q2)/2
  D=q1*q2-q12*q12
  w1=(wP-wM)/2;w2=(zP-zM)/2
  def qr(u,v):return q1*u*u+q2*v*v+2*q12*u*v
  for u,v in [(F(3,4),F(-7,5)),(F(-2,9),F(11,8))]:
      E,W=e(u,v)
      assert E==qr(u,v)+2*g1*u+2*g2*v+a0 and W==w0+w1*u+w2*v
  t={'key':key,'frame':f['expanded'],'cone':r['cone'],'peerPlane':r['peer'][0],
     'archivedCircle':r['circle'],'dominantAxis':k,
     'matrixSigns':[(q1>0)-(q1<0),(q2>0)-(q2<0),(D>0)-(D<0)]}
  if D>0:
      u0=-(q2*g1-q12*g2)/D;v0=-(-q12*g1+q1*g2)/D
      a1,w=e(u0,v0);factor=1 if q1>0 else -1
      assert a1==a0+g1*u0+g2*v0
      rho=-a1*factor
      t['positiveEllipseScale']=rho>0
      if rho>0:
          variance=factor*rho*(q2*w1*w1-2*q12*w1*w2+q1*w2*w2)/D
          assert variance>=0
          t['entireEllipseOnPositiveNappe']=w>0 and w*w>variance
          t['entireEllipseOnNegativeNappe']=w<0 and w*w>variance
          t['strictlyNoncircularInPlaneMetric']=not (q1*dot(V,V)==q2*dot(U,U) and q12*dot(U,U)==q1*dot(U,V))
          t['type']='ellipse'
      else:t['type']='pointOrEmpty'
  else:t['type']='degenerateOrOpenConic'
  Y=cross(n:=words(circ['normal']),X)
  assert dot(n,n)==dot(X,X)==1 and dot(n,X)==0
  t['savedCircleExactPlaneSamples']=[dot(sub(add(old,scale(z,r0)),Q),N)==0 for z in (X,scale(X,-1),Y,scale(Y,-1))]
  off=dot(sub(old,Q),N);ampSq=r0*r0*(dot(X,N)**2+dot(Y,N)**2)
  assert any(cross(n,N)) and ampSq>0
  t['savedWholeCircleStrictlyOneSideOfPlane']=off*off>ampSq
  t['circlePlaneRootCount']=0 if off*off>ampSq else 1 if off*off==ampSq else 2
  assert t['savedWholeCircleStrictlyOneSideOfPlane']
  lo=(off*off-ampSq)/(2*abs(off)*sum(abs(x)for x in N))
  hi=2*abs(off)/max(abs(x)for x in N)
  t['savedCirclePlaneDistanceDyadicBracketMetres']=[to_bin(lo),to_bin(hi)+1]
  assert not any(cross(n,A)) and not any(cross(sub(old,O),A))
  oldTrueRadius=radius+dot(sub(old,O),A)*s/c
  assert oldTrueRadius>0 and r0!=oldTrueRadius
  t['savedWholeCircleOffConeAtItsSection']=True
  out.append(t)
assert not todo and len(out)==2
print(json.dumps(out,sort_keys=True,separators=(',',':')))
