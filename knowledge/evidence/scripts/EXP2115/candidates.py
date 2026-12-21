from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import base64,gzip,hashlib,json,lzma,re,struct,sys
S=Path(sys.argv[1]).resolve()
scope={tuple([h,i,a,z]):(c,sz)for h,i,c,a,z,l,r,sz,k in json.load(open(sys.argv[2]))['rows']}
assert len(scope)==983 and sum(z-a for h,i,a,z in scope)==31128
prev=json.load(lzma.open(S/'EXP1645/proof.json.xz'))
expected={(h,i,a,z,l)for h,i,a,z,l in prev['proposed']}
P=Path(S/'EXP301');sys.path.insert(0,str(P))
from component_property_rows import COMPONENT,CURVATURE,ROW,prefix
rows= {(h,i):{r[0]for r in rs}for h,i,c,tag,a,z,n,rs in json.load(gzip.open(S/'EXP301/ranges.json.gz'))}
out=[]
for l in sys.stdin:
 h,c,rs=json.loads(l)
 for i,name,X in rs:
  b=base64.b64decode(X,validate=True); m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',name,re.I)
  if not m:continue
  cfg=int(m[1]);dig=hashlib.sha256(b).hexdigest()
  keys=[k for k in scope if k[:2]==(h,i)]
  if not keys:continue
  p=b.index(COMPONENT);e=b.index(CURVATURE,p)
  for k in keys:
   _,_,a,z=k
   assert scope.pop(k)==(c,len(b))
   assert z+8 in rows[h,i] and prefix(b,z+8,e)
   assert (h[:8],i,z,z+4,'componentProperties.nativeBodyAtomLE32') in expected
   assert (h[:8],i,z+4,z+8,'componentProperties.nativeFaceNodeIdLE32') in expected
   f,ts=struct.unpack_from('<II',b,a-8)
   v=tuple(struct.unpack('<'+'I'*((z-a)//4),b[a:z]))
   atom,node=struct.unpack_from('<II',b,z)
   assert 0<f<65536 and 700000000<=ts<=2200000000 and v[-1]==1
   w=[list(struct.unpack_from('<II',b,z+d))for d in (-4,-2,0,2,4)]
   out.append(dict(h=h,c=c,i=i,cfg=cfg,a=a,z=z,width=z-a,digest=dig,fid=f,stamp=ts,words=w,gapWords=v,
      headControls=[struct.unpack_from("<I",b,a+d)[0]for d in (-4,-2,2,4)],sourceEdgeControls=[v[0]==k for k in (atom,node,f,ts,node-1,node+1)],
      rawPattern=hashlib.sha256(b[a:z]).hexdigest()))
assert not scope
print(json.dumps(dict(rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
