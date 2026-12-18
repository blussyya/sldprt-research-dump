from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,203,268)]
from arrays import arrays,inputs
from virtual import recover
from feature_nodes import xml,features_tag,candidates
from topology_naming_rows import indexed_seconds
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
W=defaultdict(list)
for r in json.load(open(sys.argv[3]))['rows']:
 if r[5]=='topologyReference.shortTag' and r[4]-r[3] in (8,12,16,20):W[r[0],r[1]].append(r)
C=Counter();by=defaultdict(Counter);R=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if not any(k[0]==d for k in W):continue
 K=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if K is None:continue
 names={int(n.get('id')):(n.get('Name'),n.tag,n.get('DissectableChildren')) for n in xml(K) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  i=s['id'];b=s['data'];pending=W.get((d,i))
  if not pending:continue
  try:
   nodes=sorted((a,fid) for a,_,fid,n in candidates(b,features_tag(b)) if fid in names and names[fid][0]==n)
   A=list(arrays(b,c)); B,_=recover(b,c,A); A=sorted(A+[x[0] for x in B],key=lambda r:r[0])
  except BAD:continue
  times=indexed_seconds(b,c,{(j,v[0]) for j,v in names.items()})
  offsets=[a for a,_ in nodes]; indexes=defaultdict(list)
  for k,(a,j) in enumerate(nodes):
   z=offsets[k+1] if k+1<len(offsets) else len(b)
   options=[r for r in A if a<r[0]<z]
   if len(options)==1:indexes[j].append(options[0])
  for r in pending:
   _,_,_,a,z,_,tag,ctx,fid,time,words=r
   C['knownGap']+=1
   if fid not in names:continue
   _,kind,child=names[fid]
   by[kind]['linkedOwner']+=1
   if kind=='Sketch':child=str(fid)
   if not child or not child.isdecimal() or int(child) not in names or names[int(child)][1]!='Sketch':continue
   refs=indexes[int(child)]
   if len(refs)!=1:continue
   q=refs[0];pts,line,arc=q[2:5]
   valid=[]
   for role,ss in (('line',line),('arc',arc)):
    for r1 in ss:
     p,n=struct.unpack_from('<2I',b,r1[1]);u,v=struct.unpack_from('<2H',b,r1[3])
     if not p or n in (0,0xffffffff) or max(u,v)>=len(pts):continue
     valid.append((p,n,role,r1[0],u,v))
   raw=struct.unpack_from('<I',b,a)[0]
   leadingSig=struct.unpack_from('<i',b,a+4)[0]
   chooseP=[s for s in valid if s[0]==raw]; chooseId=[s for s in valid if s[1]==raw]
   own=[o for o,k in nodes if k==fid]
   S=by[kind]
   S['matchedIndexedChildSketch']+=1
   document=struct.unpack_from('<H',b,a-10)[0]
   exacttime=time in times.get(fid,())
   S['nullDocumentSlot']+=document==0
   S['sameIndexedSourceSecond']+=exacttime
   S['bothLocalWitnesses']+=document==0 and exacttime
   for root,opts in [('P',chooseP),('ID',chooseId)]:
    S[root+'Unique']+=len(opts)==1
   S['sameChoice']+=len(chooseP)==len(chooseId)==1 and chooseP==chooseId
   S['differentChoice']+=len(chooseP)==len(chooseId)==1 and chooseP!=chooseId
   S['neither']+=not chooseP and not chooseId
   S['short16Sentinel']+=leadingSig==-1
   S['shiftedControl']+=sum(any(t[0]==struct.unpack_from('<I',b,a+j)[0] for t in valid) for j in (-2,2))
   R.append([d,i,c,a,z,tag,ctx,fid,time,kind,int(child),q[0],raw,leadingSig,chooseP,chooseId,own,document,int(exacttime)])
print(json.dumps(dict(counts=C,by=by,rows=R),indent=2,sort_keys=True))
