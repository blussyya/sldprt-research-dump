"""Propose only graph bytes outside the atlas with a native history witness."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as atlas

graph=json.load(open(sys.argv[2]))['rows']
native={(r['h'],r['table'][0]):r for r in json.load(open(sys.argv[3]))}
targets={(q['h'][:8],q['stream']) for q in graph}
lengths={(h[:8],i):n for h,(_,_,_,_,ss) in atlas.read(186,'atlas').items()
         for i,(_,n,_) in enumerate(ss) if (h[:8],i) in targets}
existing={(h,i):r for h,i,r in atlas.read(186,'ledger') if (h,i) in targets}
for delta in atlas.ATLAS_DELTAS:
    for h,i,j,rr in atlas.checked(delta,'delta'):
        if j is None and (h,i) in existing:
            existing[h,i]=atlas.merge(existing[h,i],rr,lengths[h,i])
out=[]
by_case=[]
for q in graph:
    h,i=q['h'],q['stream']
    key=h[:8],i
    w=native[h,q['table'][0]]
    p,end,n=q['roster']
    t,z,m=q['wideEdges']
    ranges=[q['roster'][:2],q['wideEdges'][:2],q['table']]
    outside=[sum(max(0,min(hi,b)-max(lo,a))for a,b,k,*_ in existing[key]if k=='outside')for lo,hi in ranges]
    new=sum(outside)
    accepted=w['exactUnion'] and w['own']['history']['checkedMain']>0 and new==sum(hi-lo for lo,hi in ranges)
    by_case.append([h,i,q['cfg'],outside,accepted])
    if not accepted:
        continue
    fields=[[p,p+4,'compactRosterCount'],[t,t+4,'wideEdgeCount'],[t+4,z,'wideParentEdges']]+q['tableFields']
    for a in range(p+4,end,8):
        fields.extend([[a,a+4,'compactRosterKey'],[a+4,a+8,'compactRosterSecondUnknown']])
    assert sum(b-a for a,b,_ in fields)==new
    out.extend([h,i,a,b,'managerCompanionGraph.'+k] for a,b,k in fields)
print(json.dumps(dict(cases=by_case,proposed=sorted(out)),sort_keys=True,separators=(',',':')))
