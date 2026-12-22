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
   except (ET.ParseError,ValueError,zlib.error): pass
  if (m:=K.fullmatch(n)):streams.append((i,int(m[1]),bool(m[2]),base64.b64decode(v)))
 rf={k:refs(b,c,N)for i,k,kind,b in streams if kind}
 ids={v for v,_ in N}
 for i,k,kind,b in streams:
  if kind:continue
  X=W.pop((h,i),[])
  if mode=='original' and not X:continue
  A=rf.get(k,(set(),set()))
  previous=set().union(*(p|q for j,(p,q)in rf.items()if j!=k))
  loc={q:(p,t,d,j,s)for p,q,t,d,j,s in anchors(b,ids)}
  if mode=='net':
   register=defaultdict(list)
   for q,(p,t,d,j,v) in loc.items():
    if (j,v) in (A[0]|A[1]):register[t,d].append(j)
   F=set()
   for key,owners in register.items():
    if len(owners)<3 or len(set(owners))<2:continue
    raw=struct.pack('<HH',*key)
    for m in re.finditer(re.escape(raw),b):
     z=m.start()
     if z<16 or b[z-2:z]!=b'\0\0' or not 0x8000<=struct.unpack_from('<H',b,z-4)[0]<65535:continue
     if link(b,z) in (A[0]|A[1]) and link(b,z-16) in (A[0]|A[1]):
      F.add(z)
   X=[(c,z-4,z,'','','')for z in sorted(F)]
  for cc,a,z,l,r,n in X:
   if z-a!=4:continue
   assert c==cc and (mode=='net' or len(b)==n)
   left=link(b,a-12);right=link(b,z)
   C["checkedBothFlanks"]+=left is not None and right is not None
   p=loc.get(z);q=loc.get(z-16)
   tag=struct.unpack_from('<H',b,a)[0]
   independentTag=any(struct.unpack_from('<H',b,t-4)[0]==tag for t in loc if t!=z)
   C['separateAnchoredShortWord']+=independentTag
   C['rightLinkAtTypedAnchor']+=p is not None
   exact=bool(p and q and p[0]==q[0] and p[-2:]==right and q[-2:]==left)
   own=left in (A[0]|A[1]) and right in (A[0]|A[1])
   sibling=left in previous and right in previous
   shifted=sum(link(b,z+j) in (A[0]|A[1])for j in (-4,-2,2,4))
   shape=0x8000<=struct.unpack_from('<H',b,a)[0]<65535 and b[a+2:z]==b'\0\0'
   C['width4']+=1;C['shortNullShape']+=shape
   C['bothLocalSameAnchor']+=exact;C['bothOwnRF']+=own;C['bothSiblingRF']+=sibling
   C['admit']+=exact and own and shape and not shifted
   C['shifted']+=shifted
   rows.append([h,i,c,k,a,z,shape,exact,own,sibling,shifted,p[0] if exact else None,independentTag,p is not None])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
