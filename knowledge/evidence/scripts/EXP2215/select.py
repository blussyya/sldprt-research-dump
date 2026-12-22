import base64,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve();mode=sys.argv[2]
sys.path[:0]=[str(S/'EXP1281'),str(S/'EXP268'),str(S/'EXP567')]
import check_config_light_children as L
from topology_naming_rows import naming,indexed_seconds
from standalone_topology_prefixes import PAIR,prefix
raw=(S/'EXP2149/check.py').read_text();exec(raw[raw.index('def keywords'):raw.index('hist=')])
G=json.load(open(sys.argv[3]))['rows'];W=defaultdict(list)
if mode=='original':
 for h,i,c,a,z,l,r,n,k in G:W[h,i].append((c,a,z,n))
R=[];C=Counter()
def record(b,p):
 if p<0:return None
 r=naming(b,p)
 return r if r and 700_000_000<=r[-1]<=2_000_000_000 else None
for h,c,rs in map(json.loads,sys.stdin):
 N=set()
 for i,n,v in rs:
  if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',n,re.I):
   try:N.update(keywords(base64.b64decode(v),n) or ())
   except (ET.ParseError,ValueError,zlib.error):pass
 for i,n,v in rs:
  q=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
  if not q:continue
  X=W.pop((h,i),[])
  if mode=='original' and not X:continue
  b=base64.b64decode(v)
  local=defaultdict(set)
  for m in PAIR.finditer(b):
   p=m.start()-20
   if p<0 or not prefix(b,p):continue
   x=p+38
   while record(b,x):
    local[x].add(p);x+=20
  if mode=='net': X=[(c,x+16,x+36,len(b)) for x in local if x+20 in local and local[x]&local[x+20]]
  try: t=indexed_seconds(b,c,N)
  except (AssertionError,ValueError,IndexError,struct.error):t={}
  for cc,a,z,n in X:
   assert cc==c and n==len(b)
   c0,c1=record(b,a-16),record(b,a+4)
   roots=local[a-16]&local[a+4]
   C['rows']+=1
   C['bothNamingShape']+=bool(c0 and c1)
   C['sameTopologyAnchor']+=len(roots)==1
   C['rightIndexedOwner']+=bool(c1 and c1[-1]in t.get(c1[-2],()))
   C['leftIndexedOwner']+=bool(c0 and c0[-1]in t.get(c0[-2],()))
   if len(roots)==1:
    assert c0 and c1
    R.append(dict(h=h,i=i,c=c,cfg=int(q[1]),a=a,z=z,root=next(iter(roots)),digest=sha256(b).hexdigest(),
                 indexed=c1[-1]in t.get(c1[-2],())))
assert not W
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
