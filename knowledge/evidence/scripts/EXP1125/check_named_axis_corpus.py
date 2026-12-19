"""Test the named line layout in independently sourced revolutions."""
from collections import Counter
import json,math,re,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP815'))
from read_revolved_controls import (R,LR,END,T,tag,arrays,body_width,candidates,
                                    features_tag,inputs,planes,pose,recover,unit,u32,xml)
root,maps=map(Path,sys.argv[1:])
counts=Counter(); by=Counter();rows=[]
LITERAL=tag('moCompSketchEntHandle_c')
for f in inputs(root,maps):
 h,c=f['sha'],f['version']
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data']; i=s['id']
  if R not in b or LR not in b or END not in b:continue
  counts['literalFamilies']+=1
  by[c,'literalFamilies']+=1
  stat='initial'
  try:
   lw=s['name'].rsplit('-',1)[0]+'-LWDATA'
   lp=planes(next(v for v in f['streams'] if v['name']==lw),c)
   stat='keywords'
   kw=next(q for q in f['streams'] if q['type']in ('KeyWords','KeyWords__ZLB'))
   names={(int(x.get('id')),x.get('Name')):(x.tag,x.get('Type'))for x in xml(kw)if x.get('id')and x.get('Name')}
   stat='featureIndex'
   F=[(p,j,*names[j,n])for p,_,j,n in candidates(b,features_tag(b))if (j,n)in names]
   d=b.index(R)+len(R)
   stat='literalFeature'
   t0=next(p for p,t in enumerate(F)if t[0]==d)
   stop=F[t0+1][0]if t0+1<len(F)else len(b)
   stat='sameFeatureAxisClass'
   ref=b.index(LR,d,stop)+len(LR)
   end=b.index(END,ref,stop)
   stat='axisBody'
   literal=b.startswith(LITERAL,ref)
   pre=len(LITERAL)+2 if literal else 4
   classWord,_=struct.unpack_from('<HH',b,ref)
   if not literal and not 0x8000<=classWord<0xffff:
    raise ValueError('other handle class')
   t=ref+pre+body_width(c)
   if u32(b,ref+pre)!=2 or b[t+12:t+16]!=b'\xff'*4:
    raise ValueError('body')
   j=u32(b,t)
   key=u32(b,t+16+(4 if c>=7000 else 0))
   stat='sketchIndex'
   p,N,kind,_=next(q for q in F if q[1]==j)
   sketchEnd=min(q[0] for q in F if q[0]>p)
   if kind!='Sketch' or sketchEnd>d:raise ValueError('index')
   A=list(arrays(b,c));E,_=recover(b,c,A)
   G,=[e for e in A+[v[0] for v in E]if p<e[0]<e[1]<sketchEnd]
   stat='archivePose'
   frames=[]
   for m in re.finditer(b'\x02\x00\x00\x00',b[G[1]:sketchEnd]):
    q=G[1]+m.start()
    try:x=pose(b,q,c)
    except(AssertionError,IndexError,struct.error):continue
    if x[1]in lp and x[5:7]==lp[x[1]][2:]:frames.append(x)
   Q,=frames
   O,_,M,_=lp[Q[1]]
   stat='namedLine'
   line,=[o for o in G[3]if u32(b,o[1])==key]
   pts=[]
   for index in struct.unpack_from('<HH',b,line[3]):
    x,y=struct.unpack_from('<2d',b,G[2][index][3]+2)
    pts.append(tuple(O[k]+M[k*3]*x+M[k*3+1]*y for k in range(3)))
   x,y=pts
   A=unit(x,y)
   length=math.dist(x,y)
   vals=struct.unpack_from('<7d',b,end-57)
   E=[abs(vals[0]-length),math.dist(vals[1:4],x),math.dist(vals[4:],A)]
   V=[abs(vals[0]-length),math.dist(vals[1:4],y),math.dist(vals[4:],[-u for u in A])]
   counts['compared']+=1
   by[c,'compared']+=1
   k='forward' if E[0]<=T and E[1]<=T and E[2]<=1e-10 else 'reverse'if V[0]<=T and V[1]<=T and V[2]<=1e-10 else 'mixed'
   counts[k]+=1
   counts['literalHandle' if literal else 'shortHandle']+=1
   by[c,k]+=1
   def shifted(sh):
    zz=struct.unpack_from('<7d',b,end-57+sh)
    return math.dist(zz[1:4],x)<=T and math.dist(zz[4:],A)<=1e-10
   rawScalarType= 'one' if vals[0]==1.0 else 'other'
   rows.append(dict(file=h,code=c,stream=i,revolve=F[t0][1],child=j,key=key,at=end-57,ref=ref,
                    bodyAt=ref+pre,entityAt=t,literal=literal,ends=[E,V],result=k,
                    shifted=[shifted(sh) for sh in (-4,-2,2,4)],rawScalarType=rawScalarType))
  except (AssertionError,KeyError,ValueError,IndexError,struct.error,StopIteration,UnicodeError) as e:
   code='skip:'+stat+':'+type(e).__name__;counts[code]+=1;by[c,code]+=1
print(json.dumps(dict(counts=counts,by=[[c,k,n]for(c,k),n in sorted(by.items())],rows=rows),indent=1))
