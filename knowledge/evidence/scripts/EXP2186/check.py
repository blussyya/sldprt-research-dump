import base64,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve(); mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP1281'))
import check_config_light_children as L
raw=(S/'EXP2149/check.py').read_text()
exec(raw[raw.index('def keywords'):raw.index('hist=')])
W=defaultdict(list)
G=json.load(open(sys.argv[3]))['rows']; widths={r[4]-r[3]for r in G}
if mode=='original':
 for h,i,c,a,z,_,_,n,*_ in G: W[h,i].append((c,a,z,n))
C=Counter(); rows=[]
for h,c,R in map(json.loads,sys.stdin):
 N=set()
 for i,n,v in R:
  if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',n,re.I):
   try:N.update(keywords(base64.b64decode(v),n) or ())
   except (ET.ParseError,ValueError,zlib.error): pass
 for i,n,v in R:
  if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I): continue
  X=W.pop((h,i),[])
  if mode=='original' and not X:continue
  b=base64.b64decode(v); index=L.named_nodes(b,N)
  env=L.environment(b,index,c) if index else None
  if mode=='net' and env:
   _,z,rr=env
   f=rr[-1]; q=f['markerEnd']
   if z-q in widths: X.append((c,q,z,len(b)))
  for cc,a,z,n in X:
   assert c==cc and len(b)==n and b.startswith(L.VIEW,z)
   f=None; t=Counter(windows=1)
   if env and env[1]==z:
    root,_,rr=env
    last=rr[-1]; end=last['end']
    t['exactLastLightFeatureTail']+=a==last['markerEnd']
    t['exactLastLightBodyEnd']+=a==end
    p,s,q,e=L.tail(b,end,z,c)
    if a<=p<s<q<e<z:
     t['fencedTail']+=1
     x,name=L.string(b,s); assert x==q
     t['emptyName']+=not name
     t['sameAnyLightName']+=bool(name) and any(name in (l['nodeName'],l['displayName'])for l in rr)
     t['sameEnvironmentName']+=bool(name) and name==index[b.index(L.ENV)+len(L.ENV)][2]
     t['shiftedTail']+=sum(L.tail(b,end+j,z,c)is not None for j in (-4,-2,2,4))
     f=[p,s,q,e,len(rr)]
   C.update(t); rows.append([h,i,c,a,z,dict(t),f])
assert not W
print(json.dumps(dict(counts=C,parts=len({r[0]for r in rows}),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
