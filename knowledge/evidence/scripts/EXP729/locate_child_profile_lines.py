from collections import Counter
import json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192)]
from arrays import arrays,inputs
from virtual import recover
def read(p):return json.load(open(p))
Q={r[1]:r for r in read(sys.argv[3])['edgeEnds'] if r[0]=='iceActualChooserName'}
S={r[0][:8]:r for r in read(sys.argv[4])['rows']}
C=Counter();out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if d not in Q or d not in S:continue
 r=Q[d]; ref=S[d]
 a=ref[4];k=r[10] if r[10] is not None else r[12][0]
 for s in f['streams']:
  b,i=s['data'],s['id']
  if i!=ref[1]:continue
  A=list(arrays(b,c)); B,_=recover(b,c,A); A.extend(x[0] for x in B)
  row=next(rr for rr in A if rr[0]==a)
  _,_,pts,L,A,_=row
  def coords(p):
   return struct.unpack_from('<2d',b,pts[p][3]+2)
  lines=[]
  for q in L+A:
   p,n=struct.unpack_from('<2I',b,q[1])
   u,v=struct.unpack_from('<2H',b,q[3])
   lines.append((p,n,u,v))
  pnum=[v for v in lines if v[0]==k]
  eid=[v for v in lines if v[1]==k]
  C['sourceFeatureIsCutNode']+=r[8]==r[-2]
  C['onePNumber']+=len(pnum)==1
  C['oneSegmentID']+=len(eid)==1
  C['POnly']+=len(pnum)==1 and not eid
  C['BothSameLine']+=len(pnum)==len(eid)==1 and pnum==eid
  C['BothDifferentLine']+=len(pnum)==len(eid)==1 and pnum!=eid
  C['shiftedPMembership']+=len([v for v in lines if v[0]==k+1])==1
  out.append([ref[0],i,c,ref[3],ref[4],r[3],r[7],r[8],k,pnum,eid,
              [[*coords(t)] for t in pnum[0][2:]] if len(pnum)==1 else [],
              [[*coords(t)] for t in eid[0][2:]] if len(eid)==1 else [],
              ref[8],ref[-1][0]])
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
