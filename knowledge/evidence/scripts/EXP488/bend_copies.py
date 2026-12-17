"""EXP-488. Compare point-use words across saved bend-line copies."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parents[1];sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203,434)]
from arrays import inputs,arrays,u16,u32
from feature_nodes import candidates,features_tag
from flat_pattern_point_use import literal,BEND
def snapshot(b,a,z,p,L):
 refs=Counter();inc=Counter(); ends=[]
 for r in L:
  x,y=struct.unpack_from('<HH',b,r[3]);inc.update((x,y))
  if not u32(b,r[4])&1:refs.update((x,y));ends.append((x,y))
 read=[]
 for j,r in enumerate(p):
  _,x,_,y,rq,_=r
  point=u32(b,x+6)
  xy=struct.unpack_from('<dd',b,y+2)
  read.append((point,xy,u16(b,y+20),refs[j],inc[j]))
 edges={tuple(sorted((read[x][:2],read[y][:2]))) for x,y in ends if max(x,y)<len(read)}
 return [a,z,read,edges]
def main():
 g=Counter(); details=[]; deltas=Counter()
 for f in inputs(*map(Path,sys.argv[1:3])):
  d,code=f['sha'][:8],f['version']
  for ss in f['streams']:
   if ss['type']!='Config-N-ResolvedFeatures':continue
   b=ss['data'];i=ss['id'];sets=defaultdict(list)
   regs=[(a,z,p,l) for a,z,p,l,arc,_ in arrays(b,code) if (name:=literal(b,a-185)) and BEND.fullmatch(name)]
   if not regs:continue
   nodes=list(candidates(b,features_tag(b)))
   for a,z,p,l in regs:
    N=[(v,w,k) for v,w,k,_ in nodes if a-210<v<a and w<a]
    if len(N)!=1:print('bad node',d,a,N,file=sys.stderr);continue
    sets[N[0][2]].append(snapshot(b,a,z,p,l))
   for owner,series in sets.items():
    g['snapshotSeries']+=1
    g['snapshotArrays']+=len(series)
    def unique(rows,key):
     bins=defaultdict(list)
     for r in rows:bins[key(r)].append(r)
     return {k:v[0] for k,v in bins.items() if len(v)==1}
    for k,(s0,s1) in enumerate(zip(series,series[1:])):
     g['snapshotTransitions']+=1
     prev=s0[2]; now=s1[2]; check=Counter()
     keys=(('idxy',lambda r:r[:2]),('id',lambda r:r[0]),('xy',lambda r:r[1]),
           ('idxyF32',lambda r:(r[0],struct.pack('<2f',*r[1]))))
     for method,key in keys:
      A=unique(prev,key); B=unique(now,key); hits=A.keys()&B.keys()
      check[method+'Shared']+=len(hits)
      check[method+'Appearing']+=len(B.keys()-A.keys())
      check[method+'Disappearing']+=len(A.keys()-B.keys())
      check[method+'Ambiguous']+=len(now)-len(B)+len(prev)-len(A)
      for j in hits:
       row=A[j]; s=B[j]
       x=row[2];y=s[2]
       check[method+'RawIncreases']+=y>x
       check[method+'RawDecreases']+=y<x
       check[method+'RawEqual']+=y==x
       check[method+'ExactActiveIncrease']+=y-x==s[3]
       check[method+'ExactActivePlusOneIncrease']+=y-x==s[3]+1
       check[method+'ExactAllIncrease']+=y-x==s[4]
       check[method+'LocalSame']+=s[3:]==row[3:]
       x-=row[3];y-=s[3]
       check[method+'ExcessIncreases']+=y>x
       check[method+'ExcessDecreases']+=y<x
       check[method+'ExcessEqual']+=y==x
       if method=='idxy':
        deltas[y-x]+=1
        if s[3:]==row[3:]:
         check['exactAndSameIncidences']+=1
         check['exactAndSameIncidencesChanged']+=x!=y
         check['exactAndSameIncidencesDecreased']+=y<x
         check['exactAndSameIncidencesIncreased']+=y>x
      if method=='idxy':
       difference={key:B[key][2]-A[key][2] for key in hits}
       vals=list(difference.values())
       check['atLeastTwoPointPairs']+=len(vals)>=2
       check['allPointPairsSameChange']+=len(vals)>=2 and len(set(vals))==1
       for u,v in s0[3]&s1[3]:
        if u in difference and v in difference and u!=v:
         check['persistentEdgesCompared']+=1
         check['persistentEdgesSameChangeOnBothEnds']+=difference[u]==difference[v]
         check['persistentEdgesChangeOnEitherEnd']+=bool(difference[u] or difference[v])
         check['persistentEdgesSameNonzeroChangeOnBothEnds']+=bool(difference[u]) and difference[u]==difference[v]
      old=[A[x][2]-A[x][3] for x in hits]; new=[B[x][2]-B[x][3] for x in B.keys()-A.keys()]
      check[method+'AppearingExcessSum']+=sum(new)
      check[method+'RetainedPriorExcessSum']+=sum(old)
     details.append([d,i,code,owner,s0[:2],s1[:2],check])
     g.update(check)
 print(json.dumps(dict(counts=g,transitions=sorted(details),exactPositionAndIdDeltas=deltas),sort_keys=True,indent=2))
if __name__=='__main__':main()
