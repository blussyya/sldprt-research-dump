"""Find literal temporary-axis object declarations."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,203,268,302,567)]
from arrays import inputs
from feature_nodes import xml
from component_face_spans import SENTINELS
from topology_naming_rows import naming
from standalone_topology_prefixes import prefix
from manager import string

NAME=b'moTempAxisRef_w'
TAG=struct.pack('<3H',65535,1,len(NAME))+NAME
C=Counter();Q=defaultdict(Counter);rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 ids={int(x.get('id')) for x in xml(kw) if x.get('id')}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if s['type']!='Config-N-ResolvedFeatures' or TAG not in b:continue
  F=[q for q in s['parts'] if q['mode']=='frame' and q['kind'] in ('plain','partition')]
  for m in re.finditer(re.escape(TAG),b):
   a,x=m.span()
   C['literal']+=1
   out=[];V=[];strings=[]
   for h in re.finditer(re.escape(SENTINELS),b[x:x+550]):
    p=x+h.start()-20
    if not prefix(b,p):continue
    key=naming(b,p+38)
    out.append([p,p-x,key,key and key[-2] in ids])
   for h in re.finditer(rb'(?:\xc7\xcf\xff\xff){2,3}',b[x:x+650]):
    at=x+h.end()
    if at+8>len(b):continue
    z,v=struct.unpack_from('<II',b,at)
    if z==0 and 3300<=v<=22000:V.append([h.start(),(h.end()-h.start())//4,v])
   for h in re.finditer(bytes.fromhex('fffeff'),b[x:x+650]):
    a0=x+h.start()
    try:u,v=string(b,a0)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):continue
    if 4<=len(v)<=45 and v.isascii() and re.match(r'[A-Za-z]',v):
     strings.append([a0-x,len(v),bool(re.search('axis',v,re.I))])
   C['withTopologyPrefix']+=bool(out);C['withVersionMarkers']+=bool(V)
   C['axisNamedStringNearby']+=any(q[2] for q in strings)
   q=[k for k in F if 0<k['start']-x<650]
   C['withNearbyNativeFrame']+=bool(q)
   Q['prefixOffsets'][c,tuple(v[1] for v in out[:3])]+=1
   Q['versionOffsets'][c,tuple(v[0] for v in V[:3])]+=1
   rows.append([d,i,c,s['name'],a,x,out,V,strings,q])
print(json.dumps(dict(counts=C,profiles={k:[[*a,b] for a,b in v.most_common(28)] for k,v in Q.items()},rows=sorted(rows)),indent=2))
