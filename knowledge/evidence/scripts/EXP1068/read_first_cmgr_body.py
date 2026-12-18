"""Check independent CMgr body prefixes near verified atom graphs."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys
B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,191,330,582)]
from arrays import inputs
from manager import manager
from external_document_spans import declaration
from linked_atom_graph import PATTERN,rows,verify_graph,ERRORS
C=Counter();R=[];by=defaultdict(Counter)
patterns=[(name,declaration(name))for name in ('moCompSurfaceBody_c','moCompSolidBody_c')]
unit=declaration('moUnitComponent_c')
for item in inputs(*map(Path,sys.argv[1:])):
 d,c=item['sha'][:8],item['version']
 for s in item['streams']:
  if s['type']!='CMgr':continue
  b=s['data'];i=s['id']
  for m in PATTERN.finditer(b):
   try:
    graph,spans,p=rows(b,m.start());verify_graph(graph,Counter())
   except ERRORS:continue
   C['graphs']+=1
   located=[]
   for name,pattern in patterns:
    a=b.find(pattern,p,min(len(b),p+1024))
    if a>=0:located.append((a,name,len(pattern)))
   if not located:continue
   a,k,w=min(located)
   n=struct.unpack_from('<I',b,a-4)[0]
   if not 0<n<2048:continue
   try:
    mgr=manager(b)
   except (AssertionError,ValueError,UnicodeError,struct.error,IndexError):continue
   at=a+w
   if b.startswith(unit,at):q=at+len(unit);literalUnit=True
   else:q=at+2;literalUnit=False
   if q+79>len(b):continue
   mode=b[q+3]
   guard=(b[q:q+3]==bytes(3)and b[q+43:q+59]==b'\xff'*16)
   if not guard:continue
   g=[v for v in mgr if v[0]<a]
   if not g:continue
   cfg=g[-1][3]
   C['bodyStarts']+=1
   by[c][k+':'+str(mode)]+=1
   one,two=struct.unpack_from('<II',b,q+7)
   R.append(dict(file=item['sha'],stream=i,version=c,config=cfg,graphEnd=p,start=a,count=n,
                 kind=k,mode=mode,first=one,second=two,componentAt=q,literalUnit=literalUnit))
print(json.dumps(dict(counts=C,by=by,rows=sorted(R,key=lambda r:(r['file'],r['stream'],r['start']))),indent=1))
