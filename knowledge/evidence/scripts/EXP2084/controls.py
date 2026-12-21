from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
p=D/'exact.py'
l=Path(sys.argv[2])
summary=json.load(open(l))
exec(compile(p.read_text().split('out=[]; counts=Counter();uncaptured=[]')[0],str(p),'exec'))
FD={tuple(v[k] for k in ('h','stream','frame')):{r['curve']:r for r in v['rows']}for v in json.load(sys.stdin)}
out=[]
for q in summary['results']:
 for r in q.get('rows',[]):
  if not (r[3]=='savedUVDomainRefused' and r[5]==['root','literalRoot','strictXYZCell']):continue
  n,a,coarse,*_=r
  frame=FD[tuple(q['key'])]
  key=q['curve'];j=q['axis']
  w=frame[key];D0=bytes.fromhex(w['data'][2]);P=bytes.fromhex(w['xyz'][2])
  B=surface(w)
  O,N=map(words,w['plane'])
  pts=struct.unpack_from('>3d',P,24*n)
  xyz=tuple(map(dec,pts));Y=signed_cells(pts,P[24*n:24*n+24])
  off=32*n+16
  uv=tuple(map(dec,struct.unpack_from('>2d',D0,off)))
  E=([(*z[:3],z[4],z[4])for z in B[0]],B[1])
  g,root,coord=cut(E,O,N,j,uv)
  assert g=='root' and root==uv[j] and result(coord,xyz,Y)=='strictXYZCell'
  def ctl(B0,v):
   o,s,p=cut(B0,O,N,j,v)
   return o=='root' and s==v[j] and result(p,xyz,Y) in ('literalExact','strictXYZCell')
  C=[]
  for t in (-4,-2,2,4):
   if 0<=off+t<=len(D0)-16:
    t0=struct.unpack_from('>2d',D0,off+t)
    C.append([t,all(isfinite(x) and x!=-3.14158e13 for x in t0) and ctl(E,tuple(map(dec,t0)))])
  C.append(['swap',ctl(E,uv[::-1])])
  C.append(['otherSupport',ctl(E,tuple(map(dec,struct.unpack_from('>2d',D0,32*n))))])
  for i,e in enumerate(B[0][1-j][3]):
    v=list(uv);v[1-j]=e
    C.append([f'originalLimit{i}',ctl(E,v)])
  alt=[]
  for si,w2 in sorted({z['surface']:z for z in frame.values()}.items()):
    if si==w['surface'] or w2['rat'] or any(aa['periodic']for aa in w2['axes']):continue
    try: BB=surface(w2)
    except (ValueError,AssertionError): continue
    if BB[0][j][1:3]!=(1,2):continue
    BBext=([(*z[:3],z[4],z[4]) for z in BB[0]],BB[1])
    alt.append([si,ctl(BBext,uv)])
  nativeFirst='L'==w['limits'][0][1] and bytes.fromhex(w['limits'][0][2][2])==P[:24] and n==0
  G,d0,n0,*_=B[0][j]
  out.append(dict(key=q['key'],curve=key,row=n,at=a,coarse=coarse,nativeFirstLimitEcho=nativeFirst,
     solvedEndpoint=root in (G[d0],G[n0]),solvedStoredWordHash=sha256(struct.pack('>d',float(root))).hexdigest(),
     check=C,wrongSplineCount=len(alt),wrongSplineMatches=[i0 for i0,match in alt if match],
     projectionMatchesSavedXYZLiterally=tuple(coord)==xyz))
assert len(out)==7
print(json.dumps(out,sort_keys=True,separators=(',',':')))
