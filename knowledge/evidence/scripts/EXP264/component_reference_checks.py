"""EXP-264. Locate the topology reference after the versioned component body."""
import collections,gzip,hashlib,json,re,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/'EXP199'),str(B/'EXP183')]
from source_refs import body_width
from arrays import inputs,u16,u32
def decl(name):
 b=name.encode();return struct.pack('<HHH',65535,1,len(b))+b
names=['moCompEdge_c','moCompFace_c','moCompVertex_c']
target=['moEdgeRef_c','moFaceRef_c','moVertexRef_c']
C=collections.Counter();R=[]
for f in inputs(*map(Path,sys.argv[1:3])):
 d,code=f['sha'],f['version']
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b,i=s['data'],s['id']
  if code<4700:continue
  for k,v in zip(names,target):
   D=decl(k);FOLLOW=decl(v);arity=0;W=body_width(code)
   for m in re.finditer(re.escape(D),b):
    a,p=m.span()
    try:
     C[k+'.declaration']+=1
     t=u16(b,p)
     if t<0x8000 or t>=65535 or u16(b,p+2)!=2:continue
     q=p+2;r=q+W
     n0=u16(b,r);n1=u16(b,r+1)
     e0=b.startswith(FOLLOW,r);e1=b.startswith(FOLLOW,r+1)
     M=[[r+[0,1][j],n] for j,n in enumerate((n0,n1)) if n>=0x8000]
     F=[j for j,e in enumerate((e0,e1)) if e]
     for z,t0 in M:
      if t0==65535 and b.startswith(FOLLOW,z):
       pp=z+len(FOLLOW)
      elif t0<65535:
       pp=z+2
      else:continue
      if pp+38>len(b):continue
      hdr=struct.unpack_from('<III',b,pp)
      expected=[1,0] if v!='moVertexRef_c' else [0xffffffff,0xffffffff]
      if list(hdr[:2])==expected and b[pp+20:pp+28]==struct.pack('<d',1e100) and b[pp+28:pp+36]==struct.pack('<d',1e100):
       C[k+'.matchedOffset'+str(z-r)]+=1
       C[k+'.nativeRefDeclared']+=t0==65535
       C[k+'.componentFlagZero']+=b[r]==0
       C[k+'.componentPrefixWord2']+=u16(b,q)==2
       R.append([f['sha'],i,code,k,a,p,q,r,z,pp,hdr[2],t0,*F])
    except (AssertionError,IndexError,struct.error):continue
blob=json.dumps(sorted(R),separators=(',',':')).encode()
Path(sys.argv[3]).write_bytes(gzip.compress(blob,mtime=0))
print(json.dumps(dict(counts=C,rangesSHA256=hashlib.sha256(blob).hexdigest()),indent=2,sort_keys=True))
