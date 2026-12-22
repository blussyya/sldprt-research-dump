import base64,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve(); mode=sys.argv[2]
sys.path[:0]=[str(S/'EXP362'),str(S/'EXP268'),str(S/'EXP1281')]
import check_config_light_children as L
from topology_naming_rows import indexed_seconds
from cross_archive_naming import anchors
raw=(S/'EXP2149/check.py').read_text();exec(raw[raw.index('def keywords'):raw.index('hist=')])
G=json.load(open(sys.argv[3]))['rows']; W=defaultdict(list)
if mode=='original':
 for h,i,c,a,z,l,r,n,k in G: W[h,i].append((c,a,z,l,r,n))
P=re.compile(rb'\xff\xff\x01\x00([\x0e-\x40])\x00(mo[A-Za-z0-9_]+IdRep_c)')
K=re.compile(r'(?:Contents/)?Config-(\d+)(-ResolvedFeatures)?',re.I)
C=Counter(); rows=[]
def link(b,p):
 if not 0<=p<=len(b)-12:return
 t,d,i,s=struct.unpack_from('<HHII',b,p)
 if 0x8000<=t<65535 and d<0x7fff and 700_000_000<=s<=2_000_000_000:return i,s
def refs(b,c,N):
 ids={i for i,_ in N}
 try: p={(i,v)for i,vals in indexed_seconds(b,c,N).items()for v in vals}
 except (AssertionError,IndexError,ValueError,struct.error):p=set()
 q={(i,v)for _,_,_,_,i,v in anchors(b,ids)}
 return p,q
for h,c,R in map(json.loads,sys.stdin):
 N=set(); streams=[]
 for i,n,v in R:
  if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',n,re.I):
   try:N.update(keywords(base64.b64decode(v),n) or ())
   except (ET.ParseError,ValueError,zlib.error):pass
  if (m:=K.fullmatch(n)):streams.append((i,int(m[1]),bool(m[2]),base64.b64decode(v)))
 rf={k:refs(b,c,N)for i,k,kind,b in streams if kind}
 for i,k,kind,b in streams:
  if kind:continue
  X=W.pop((h,i),[])
  if mode=='original' and not X:continue
  if mode=='original':
   C['gaps']+=len(X)
   C['bytes']+=sum(z-a for _,a,z,*_ in X)
  A=rf.get(k,(set(),set()))
  other=set().union(*(p|q for j,(p,q)in rf.items()if j!=k))
  for m in P.finditer(b):
   a,y=m.span()
   if len(m[2])!=m[1][0] or b[y:y+2]!=b'\0\0':continue
   z=y+2
   r=link(b,z)
   if r is None:continue
   if mode=='original':
    X0=[q for q in X if q[1]<=a<y<=q[2]==z]
    if not X0:continue
    (cc,l,_,left,right,n),=X0
    assert cc==c and n==len(b) and link(b,l-12)
   else:l=None;left=right=None
   own=r in A[0] or r in A[1]
   shifted=sum((j:=link(b,z+d)) is not None and (j in A[0] or j in A[1])for d in (-4,-2,2,4))
   C['literalFenced']+=1;C['sameOwnRF']+=own;C['ownIndexedFeature']+=r in A[0];C['ownArchiveNaming']+=r in A[1]
   C['siblingOnly']+=r in other and not own;C['shiftedOwner']+=shifted
   rows.append([h,i,c,k,a,y,z,m[2].decode(),r in A[0],r in A[1],r in other,shifted,l,left,right])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
