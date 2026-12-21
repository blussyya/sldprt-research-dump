from pathlib import Path
import sys
S=Path(sys.argv[1])
prior_source=S/'EXP2079/exact.py'
code=prior_source.read_text()
head=code[:code.index('ref={}')]
helper=code[code.index('ctx={}'):code.index('out=[]')]
exec(compile(head+helper,str(prior_source),'exec'))

ref={}
for f in json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']:
 for r in f['records']:
    if f['h'].startswith(('a4ecc6f5','c292e7e2')) and r['uvType']==4 and r['surfaceOrder'][0][1]=='PLANE' and r['surfaceOrder'][1][1]=='B_SURFACE':
      key=(f['h'],f['stream'],f['frame'])
      a,z=r['dataRange']
      n=sum(j in L[key] for j in range(a,z))
      if n:ref[(*key,r['curve'])]=(f,r,n)
assert len(ref)==113
assert sum(x[2] for x in ref.values())==12488

def dot(a,b):return sum(v*w for v,w in zip(a,b,strict=True))
def cut(B,O,N,j,uv):
 A,C=B
 u,q,n,_,_=A[j]
 assert q==1 and n==2
 x,y=u[q],u[n]
 other=uv[1-j]
 # The linear support is evaluated at its occupied knot endpoints, not a proposed trim.
 k=1-j
 V,d,n,P,E=A[k]
 if not(len(P)==len(E)==2 and max(V[d],P[0],E[0])<=other<=min(V[n],P[1],E[1])):return ('orthogonalDomainRefused',None,None)
 i=min(n-1,max(d,bisect_right(V,other)-1))
 nc=A[1][2]
 def control(axis,ix):
    return C[axis*nc+ix] if j==0 else C[ix*nc+axis]
 a,b=[deboor(V,d,i,other,[control(k,m)for m in range(i-d,i+1)]) for k in range(2)]
 assert a[3]==b[3]==1
 z0,z1=[dot(N,tuple(w-o for w,o in zip(v[:3],O,strict=True))) for v in (a,b)]
 if z0==z1:
   return ('entireGenerator' if z0==0 else 'parallelGenerator',None,None)
 f=z0/(z0-z1)
 uv0=x+f*(y-x)
 p=tuple((1-f)*s+f*t for s,t in zip(a[:3],b[:3],strict=True))
 test=list(uv);test[j]=uv0
 assert dot(N,tuple(w-o for w,o in zip(p,O,strict=True)))==0
 return ('root' if eligible(A,test) else 'rootOutsideLiteralDomain',uv0,p)

def signed_cells(values,raw):
 return [cell(x,bool(raw[8*j]&128)) for j,x in enumerate(values)]

def status(root,q,A):
 if root is None:return None
 if root==q:return 'literalRoot'
 if A[0]<root<A[1]:return 'strictRootCell'
 return 'rootCellMiss'

def uv_plane_exclusion(B,uv,C,O,N):
 A=B[0]
 idx=[min(n-1,max(d,bisect_right(K,x)-1))for (K,d,n,*_),x in zip(A,uv,strict=True)]
 if not all(len(P)==len(E)==2 and max(K[i],P[0],E[0])<=a<=b<=min(K[i+1],P[1],E[1])
            for (K,d,n,P,E),i,(a,b) in zip(A,idx,C,strict=True)):
     return 'UVBoxCrossesGuard'
 v=eval3(B,uv)
 deriv=slope_bounds((tuple(A),B[1]),*idx)
 max_s=[sum(abs(n)*d for n,d in zip(N,d,strict=True)) for d in deriv]
 span=[max(x-a,b-x)for (a,b),x in zip(C,uv,strict=True)]
 k=dot(N,tuple(x-o for x,o in zip(v,O,strict=True)))
 return 'UVBoxPlaneExcluded' if abs(k)>dot(max_s,span) else 'UVBoxPlaneUnresolved'

def xyz_plane_exclusion(B,O,N):
 c=[sorted((a*n,b*n)) for (a,b),n in zip(B,N,strict=True)]
 d=dot(O,N)
 lo,hi=[sum(a[j]for a in c)-d for j in (0,1)]
 return 'XYZBoxPlaneExcluded' if lo>0 or hi<0 else 'XYZBoxPlaneNotExcluded'

out=[]; counts=Counter();uncaptured=[]
for f in json.load(sys.stdin):
 key=tuple(f[k] for k in ('h','stream','frame'))
 for r in f.get('rows',[]):
  old=ref.pop((*key,r['curve']),None)
  if old is None: continue
  f0,c,coarseBytes=old
  assert [f['streamDigest'],f['expandedDigest']]==[f0['streamDigest'],f0['expandedDigest']]
  assert [r['support'],r['chart'],r['id'],r['count'],r['data'][:2],r['xyz'][:2]]==[c['surfaceOrder'],c['chart'],c['data'],c['sampleCount'],c['dataRange'],c['positionRange']]
  C={'curve':r['curve'],'support':r['support'],'chart':r['chart'],'data':r['id'],'nurbs':r['nurbs'],'face':r['face'],
     'key':key,'expandedDigest':f['expandedDigest'],'streamDigest':f['streamDigest'],'coarseBytes':coarseBytes}
  out.append(C)
  try:
    B=surface(r)
    if r['rat'] or any(a['periodic'] for a in r['axes']):raise ValueError()
    [j]=[j for j,A in enumerate(B[0]) if A[1:3]==(1,2)]
    O,N=map(words,r['plane']);assert any(N)
  except (ValueError,AssertionError,ZeroDivisionError):
    C['refused']='not one witnessed nonrational linear axis';counts['curve refusal']+=1;continue
  C['axis']=j
  C['planeNormalUnit']=dot(N,N)==1
  H=bytes.fromhex(r['data'][2]); XYZ=bytes.fromhex(r['xyz'][2])
  for q,(i,k,rev) in enumerate(r['limits']):
    if k!='L':continue
    b=bytes.fromhex(rev[2]); assert len(b)==24
    hits=[j for j in range(r['count'])if XYZ[24*j:24*j+24]==b]
    assert [q,i,k,0,hits] in c['limitWitnesses']
    if hits:C.setdefault('typedLimitEchoes',[]).append([q,i,hits])
  rows=[];C['rows']=rows
  for n,(w,xx) in enumerate(zip(struct.iter_unpack('>4d',H),struct.iter_unpack('>3d',XYZ),strict=True)):
    a=r['data'][0]+n*32+16
    coarse=[all(x in L[key] for x in range(a+j*8,a+j*8+8))for j in (0,1)]
    if not any(coarse):continue
    counts['coarseRows']+=1
    try:
      uv=tuple(map(dec,w[2:])); xyz=tuple(map(dec,xx))
    except AssertionError:
      rows.append([n,a,coarse,'nullOrNonfinite']);counts['nullOrNonfinite']+=1;continue
    if not eligible(B[0],uv):
      domains=[]
      for (K,d,N0,A,E),v in zip(B[0],uv,strict=True):
        domains.append([K[d]<=v<=K[N0],len(A)==2 and A[0]<=v<=A[1],len(E)==2 and E[0]<=v<=E[1]])
      extTest=None
      if all(d[0] and d[2] for d in domains):
        Bext=([(*z[:3],z[4],z[4]) for z in B[0]],B[1])
        W=signed_cells(w[2:],H[32*n+16:32*n+32])
        unit=signed_cells(xx,XYZ[24*n:24*n+24])
        g,s2,p=cut(Bext,O,N,j,uv)
        uvHit=status(s2,uv[j],W[j]) if g=='root' else None
        xyzHit=result(p,xyz,unit) if p is not None and g=='root' else None
        extTest=[g,uvHit,xyzHit]
        counts['extendedOnly']+=1
        if uvHit in ('literalRoot','strictRootCell') and xyzHit in ('literalExact','strictXYZCell'):
           counts['extendedJointCandidates']+=1
      rows.append([n,a,coarse,'savedUVDomainRefused',domains,extTest]);counts['savedUVDomainRefused']+=1;continue
    base=signed_cells(w[2:],H[32*n+16:32*n+32]);q3=signed_cells(xx,XYZ[24*n:24*n+24])
    group,sol,coord=cut(B,O,N,j,uv)
    v=dot(N,tuple(x-o for x,o in zip(xyz,O,strict=True)))
    inc='literalPlane' if v==0 else 'notLiteralPlane'
    a3=result(coord,xyz,q3) if coord is not None and group=='root' else None
    b3=status(sol,uv[j],base[j]) if group=='root' else None
    alt=[]
    for name,vv,box in [('swap',uv[::-1],base[::-1]),('otherSupport',tuple(map(dec,w[:2])),signed_cells(w[:2],H[32*n:32*n+16]))]:
      g,s,p=cut(B,O,N,j,vv)
      hit=status(s,vv[j],box[j]) if g=='root' else None
      alt.append([name,g,hit,result(p,xyz,q3) if p is not None and g=='root' else None])
    bound=uv_plane_exclusion(B,uv,base,O,N)
    xyzBound=xyz_plane_exclusion(q3,O,N)
    counts[bound]+=1
    counts[xyzBound]+=1
    if bound=='UVBoxPlaneExcluded' or xyzBound=='XYZBoxPlaneExcluded':counts['jointBoxPlaneExcluded']+=1
    T=[n,a,coarse,group,b3,a3,inc,alt,bound,xyzBound]
    rows.append(T)
    counts[group]+=1
    if b3:counts['root:'+b3]+=1
    if a3:counts['cutXYZ:'+a3]+=1
    counts['savedXYZ:'+inc]+=1
    if b3 in ('strictRootCell','literalRoot') and a3 in ('strictXYZCell','literalExact'):
      counts['jointCandidates']+=1

assert len(out)+len(ref)==113
for k,(f,r,n) in sorted(ref.items()):
 uncaptured.append([*k,r['surfaceOrder'],n])
print(json.dumps(dict(results=out,counts=counts,uncaptured=uncaptured),sort_keys=True,separators=(',',':')))
