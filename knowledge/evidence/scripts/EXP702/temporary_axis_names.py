"""Compare checked native axes with the earlier named source."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

L={(r[0],r[1],r[3]):r for r in json.load(open(sys.argv[3]))['rows']}
N=defaultdict(list)
for r in json.load(open(sys.argv[4]))['rows']:N[r[0],r[1]].append(r)
C=Counter();hits=defaultdict(set);counts=Counter();out=[]
BAD=(AssertionError,IndexError,KeyError,ValueError,UnicodeError,struct.error)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 names={(int(z.get('id')),z.get('Name')):z.tag for z in xml(kw) if z.get('id') and z.get('Name')}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if not N[d,i]:continue
  try:features=sorted((a,k,names[k,n]) for a,z,k,n in candidates(b,features_tag(b)) if (k,n) in names)
  except BAD:features=[]
  for r in N[d,i]:
   at,a,kind,_,refEnd=r[3:8]
   native,projected,control=r[-3:]
   vis=[m for _,_,A in native for m in A]
   nid={m[0] for m in vis}
   bodies={m[1] for m in vis}
   types={m[2] for m in vis}
   radii={m[3] for m in vis}
   C['receiver.'+kind]+=1
   C['exact.'+kind]+=bool(vis)
   for x in types:C['exactNativeType.'+x]+=1
   source=L.get((d,i,at))
   if not source or len(source[-1])!=1:continue
   _,short,p,k,v=source[-1][0]
   C['exactAxisWithGuardedNamedPrefix']+=bool(vis) and bool(k)
   overlap=next((n for n in features if k and n[1]==k[-2] and n[0]<at),None)
   C['knownEarlierSourceName']+=overlap is not None
   C['knownEarlierSourceWithExactAxis']+=bool(vis) and overlap is not None
   if overlap:C['sourceFeatureRole.'+overlap[-1]]+=1
   checks=[]
   for qty,S in [('faceNumber',nid),('bodyPointer',bodies)]:
    if len(S)!=1:continue
    val=next(iter(S));C['single.'+qty]+=1
    for wz in (2,4):
     for block,lo,hi in [('body',source[4],p),('topology',p,p+38),('naming',p+38,min(refEnd,p+125)),('tail',max(p+125,refEnd-90),refEnd)]:
      for at2 in range(lo,hi-wz+1):
       old=int.from_bytes(b[at2:at2+wz],'little')
       if old==val:
        token=(qty,block,at2-lo,wz)
        if val>3:hits[token].add(old)
        counts[token]+=1
        checks.append([qty,block,at2-lo,wz,old])
   out.append([d,i,c,at,p,k,overlap,sorted(nid),sorted(bodies),sorted(types),sorted(v for v in radii if v is not None),checks])
print(json.dumps(dict(counts=C,probes=[[*k,n,len(hits[k])] for k,n in counts.most_common(45)],rows=sorted(out)),indent=2))
