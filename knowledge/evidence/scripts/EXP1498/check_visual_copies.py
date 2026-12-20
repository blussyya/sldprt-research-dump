import collections as C, hashlib,json,lzma,struct,sys,zlib
from pathlib import Path
S,ROOT,SCOPE=map(Path,sys.argv[1:4])
A=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
N=('c0ef9eb3','47b2b860')
L=struct.pack('<3H',65535,1,20)+b'moVisualProperties_c'
P=struct.pack('<3H',65535,1,20)+b'moPartConfigObject_c'
def get(raw,h,i):
 chunks=[]
 for a,z,k,*r in A[h][3]:
  if r and r[0]==i and k in ('deflate','stream','miniStream'):
   chunks.append((0 if k=='deflate' else r[1],zlib.decompress(raw[a:z],-15) if k=='deflate' else raw[a:z]))
 return b''.join(v for _,v in sorted(chunks))
D=C.defaultdict(list)
for _,l,r,rows in json.load(SCOPE.open()):
 if (l,r)==('cnfgObjs.keywordFeatureId','cnfgObjs.partObjectClass'):
  for h,i,c,a,z in rows:
   if h[:8] in N:D[h].append((i,c,a,z))
out=[]
for f in ROOT.rglob('*'):
 if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
 raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
 if h not in D:continue
 W=D.pop(h)
 i0=W[0][0]; b=get(raw,h,i0)
 assert b.startswith(P,2) and b.index(L)==38
 first=next(a for i,c,a,z in W if b.startswith(L,a+2))
 u=first+2+len(L);v=b[u:u+192]
 roles=[]
 for j,(kind,_,_) in enumerate(A[h][4]):
  if kind not in ('Config-N','CMgr','Config-N-ResolvedFeatures','CnfgObjs') or j==i0:continue
  m=get(raw,h,j)
  offsets=[]
  a=0
  while (x:=m.find(v,a))!=-1:
   offsets.append([x,m[:x].endswith(L)])
   a=x+1
  roles.append([j,offsets])
 for i,c,a,z in W:
  q=a+(28 if a==first else 4)
  assert c==15000 and i==i0 and q+192==z
  assert b[a:a+2]==bytes(2)
  assert a==first or b[a+2:a+4]==bytes.fromhex('0380')
  assert b[z:z+2]==bytes.fromhex('0180')
  shifted=sum(b[q+d:q+d+192]==v for d in (-4,-2,2,4))
  assert not shifted
  out.append([h,i,c,a,z,q,q==u,b[q:z]==v,roles,shifted,hashlib.sha256(v).hexdigest()])
assert not D
print(json.dumps(sorted(out),separators=(',',':')))

