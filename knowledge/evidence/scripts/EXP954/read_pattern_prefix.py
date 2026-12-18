import json, pathlib, re, struct, sys
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parents[1]/'EXP203'))
from feature_nodes import candidates,features_tag,inputs,xml
K=b'moLPatternSurfIdRep_c'
HEADER=struct.pack('<HHH',65535,1,len(K))+K
A=b'moLPattern_c'
TYPE=struct.pack('<HHH',65535,1,len(A))+A
out=[]
seen=set()
def get(b,q):
 if q<0 or q+12>len(b):return None
 return struct.unpack_from('<HHII',b,q)
for part in inputs(*map(P,sys.argv[1:])):
 sha=part['sha']
 if sha in seen:continue
 seen.add(sha)
 C={}
 for x in part['streams']:
  if x['type'] in ('KeyWords','KeyWords__ZLB'):
   for e in xml(x):
    if e.get('id') and e.get('Name'): C.setdefault(int(e.get('id')),set()).add(e.tag)
 for x in part['streams']:
  if x['type']!='Config-N-ResolvedFeatures' or HEADER not in x['data']:continue
  b=x['data'];n=features_tag(b);fields=list(candidates(b,n));I={k for (_,_,k,_) in fields}
  for m in re.finditer(re.escape(HEADER),b):
   q=m.end()
   tag,doc,own,stamp=get(b,q+2)
   tag2,doc2,seed,st2=get(b,q+18)
   prev=[x for x in fields if x[1]<=q]
   latest=prev[-1] if prev else None
   prevTyped=[x for x in prev if b[max(0,x[0]-len(TYPE)):x[0]]==TYPE]
   key=dict(file=sha,code=part['version'],stream=x['id'],position=q,zero=b[q:q+2]==b'\0\0',
    sharedClass=(tag,doc)==(tag2,doc2),tag=tag,doc=doc,owner=own,seed=seed,ownerWord=stamp,seedWord=st2,
    ownerInNamedTree=own in I,seedInNamedTree=seed in I,ownerInKeywords=own in C,seedInKeywords=seed in C,
    ownerRoles=sorted(C.get(own,[])),seedRoles=sorted(C.get(seed,[])),
    nearestNamedID=latest[2] if latest else None,nearestDistance=q-latest[1] if latest else None,
    nearerTypedPattern=prevTyped[-1][2] if prevTyped else None)
   for offset in (-2,2,-4,4):
    f0=get(b,q+2+offset);f1=get(b,q+18+offset)
    key['alternate'+str(offset)]=int(f0 and f1 and (f0[0],f0[1])==(f1[0],f1[1]) and f0[2] in I and f1[2] in I)
   out.append(key)
print(json.dumps(sorted(out,key=lambda t:(t['file'],t['stream'],t['position'])),indent=2))
