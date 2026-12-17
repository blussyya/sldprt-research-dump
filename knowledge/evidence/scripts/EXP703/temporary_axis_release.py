"""Compare the tail release with independent feature timestamps."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import struct
import sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,203,268)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml,body,history

C=Counter();F=Counter();Q=[]
W=defaultdict(list);R={}
for r in json.load(open(sys.argv[3]))['rows']:
 W[r[0],r[1]].append(r)
for r in json.load(open(sys.argv[4]))['rows']:
 R[r[0],r[1],r[3]]=r
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 ss={s['type']:s for s in f['streams']}
 kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
 names={(int(v.get('id')),v.get('Name')) for v in xml(kw) if v.get('id') and v.get('Name')}
 try:
  releases,_=history(ss['History'])
 except BAD:releases=set()
 recorded={k for k,_ in releases}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if not W[d,i]:continue
  try:
   ns=sorted((p,z,k) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in names)
  except BAD:continue
  for _,_,_,at,q,m,e,v,end,lim,ln,u0,u1,u2 in W[d,i]:
   if u1!=1 or u2!=0:continue
   C['guarded']+=1
   n=next((j for j in range(len(ns)-1,-1,-1) if ns[j][0]<at),None)
   if n is None:continue
   _,p,owner=ns[n]
   stop=ns[n+1][0] if n+1<len(ns) else len(b)
   try:data,_=body(b,p,stop,c)
   except BAD:continue
   if not data:continue
   created,_,changed=struct.unpack_from('<III',b,data[1]+21)
   rr=R.get((d,i,at));H=rr[-1] if rr else []
   source=H[0][3][-2] if len(H)==1 and H[0][3] else None
   C['clockCompared']+=1
   C['sourceKnown']+=source is not None
   C['savedRelease']+=v==c
   C['ownerCreated']+=v==created
   C['ownerChanged']+=v==changed
   C['inHistory']+=v in recorded
   F[c,v,created,changed]+=1
   Q.append([d,i,c,at,owner,source,m,e,v,created,changed])
print(json.dumps(dict(counts=C,forms=[[*k,n] for k,n in F.most_common(25)],rows=sorted(Q)),indent=2))
