"""Read the two checked source rectangles into a local, private scratch file."""
from collections import Counter
from pathlib import Path
import json,math,re,struct,sys
BA=Path(__file__).resolve().parents[1]
for n in (183,191,192,195,203,214,216,530):
 sys.path.insert(0,str(BA/f'EXP{n}'))
from arrays import arrays,inputs
from manager import string
from virtual import recover
from parameters import keyword
from feature_nodes import candidates,features_tag
from extended_sketch_dimensions import newwalk
from dimensions import measure
from bisect import bisect_right
Z=Counter();results=[]
K={(23,'#b2'),(39,'#b1')}
root,maps,output=map(Path,sys.argv[1:])
for f in inputs(root,maps):
 if not f['sha'].startswith('118a3cb0'):continue
 s0={s['type']:s for s in f['streams']}
 kw=set(keyword(s0.get('KeyWords',s0.get('KeyWords__ZLB')))[0])
 c=f['version']
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data']
  tags=features_tag(b)
  features=[x for x in candidates(b,tags)if (x[2],x[3])in kw]
  fx=[x[0]for x in features]
  A=list(arrays(b,c));others,_=recover(b,c,A)
  a0=sorted(A+[r[0]for r in others],key=lambda x:x[0])
  BY=[]
  for j,sk in enumerate(a0):
   a,v=sk[:2];n=bisect_right(fx,a)-1
   if n<0:continue
   start,q,feature,_=features[n]
   if feature not in (23,39):continue
   u=a0[j+1][0]if j+1<len(a0)else len(b)
   u=min(u,fx[n+1]if n+1<len(fx)else len(b))
   if v>=u or v+38>=len(b):continue
   Z['sketches']+=1
   p,L,R=newwalk(b,v+30,c,u)
   Z['walked']+=1
   for _,_,RR in L:
    for row in RR:
     row_start,a,x,o,p,z,kind,typ,num,flag,form,handles=row
     values=[]
     for x0 in range(a+4,x-17):
      if b[x0:x0+3]!=b'\xff\xfe\xff':continue
      try:q,n0=string(b,x0)
      except (AssertionError,IndexError,UnicodeDecodeError,struct.error):continue
      if q+18==x:values.append(n0)
     if len(values)!=1:continue
     n0,=values
     if (feature,n0.casefold()) not in K:continue
     v0=struct.unpack_from('<d',b,x)[0]
     check={}
     for name in [kind]if kind else ['sgPntPntDist','sgPntPntHorDist','sgPntPntVertDist','sgPntLineDist','sgLLDist','sgCircleDim']:
      if len(handles)!=2:continue
      E=measure(b,sk,name,[(0,t[-1])for t in handles])
      if E is not None:
       check[name]=E
     assert (typ,flag,[h[-1]for h in handles])==(1,0,[3,1])
     assert check['sgPntPntHorDist']<=1e-10
     assert abs(check['sgPntPntVertDist']-v0)<=1e-10
     Z['targets']+=1
     Z['matched']+=any(abs(y-v0)<=1e-10 for y in check.values())
     BY.append(dict(feature=feature,valueAt=x,name=n0,kind=kind,type=typ,flag=flag,slots=[t[-1]for t in handles],
                    valueMetres=v0,measured=check,
                    coords=[struct.unpack_from('<2d',b,p[3]+2) for p in sk[2]],
                    lines=[struct.unpack_from('<2H',b,p[3]) for p in sk[3]],
                    arcs=[struct.unpack_from('<2H',b,p[3]) for p in sk[4]]))
  results.append(dict(file=f['sha'],stream=s['id'],rows=BY))
assert len(results)==25 and Z['targets']==50 and Z['matched']==50
output.write_text(json.dumps(dict(counts=Z,rows=results),indent=1))
