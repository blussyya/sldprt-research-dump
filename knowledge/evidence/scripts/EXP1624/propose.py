"""Refine only exact zero separator words inside independently counted records."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as P
w=json.loads(Path(sys.argv[2]).read_text())
for r in json.loads(Path(sys.argv[3]).read_text()):
    if len(r['matches'])!=1 or len(r['zeros'])!=2:
        continue
    o=r['matches'][0];q=r['zeros'][1]
    if len(o['loops'])!=2 or r['n']-3!=sum(o['loops']) or [q-2,r['n']-q-1]!=o['loops']:
        continue
    assert r['zeros'][0]==0 and r['n']>q+1 and q>2
    w.append(dict(h=r['h'],exactSeparators=[[r['stream'],r['q']+2*q,o['face'],o['begin'],None]]))
groups={}
for r in w:
    groups.setdefault(r['h'],[]).extend(r['exactSeparators'])
w=[dict(h=h,exactSeparators=rs)for h,rs in sorted(groups.items())]
assert len(w)==4 and sum(len(r['exactSeparators'])for r in w)==26
wanted={(r['h'][:8],i):r['h'] for r in w for i,a,f,s,loops in r['exactSeparators']}
old={(d,i):rows for d,i,rows in P.read(186,'ledger')if (d,i)in wanted}
meta=P.read(186,'atlas')
s={k:meta[v][4][k[1]][1]for k,v in wanted.items()}
for e in P.ATLAS_DELTAS:
    for d,i,j,rs in P.checked(e,'delta'):
        if (d,i)in wanted and j is None:
            old[d,i]=P.merge(old[d,i],rs,s[d,i])
out=[]
for r in w:
    d=r['h'][:8]
    ids=sorted({x[0]for x in r['exactSeparators']})
    for i in ids:
        spans=[]
        for j,a,f,n,loops in r['exactSeparators']:
            if i!=j:continue
            k,=[k for x,y,k,*_ in old[d,i]if x<=a<a+2<=y]
            assert 'Unknown'in k or k=='outside',(d,i,a,k)
            spans.append([a,a+2,'importedFace.completeTwoLoopSeparatorU16',1624,k])
        P.merge(old[d,i],spans,s[d,i])
        out.append([d,i,None,spans])
print(json.dumps(out,separators=(',',':')),end='')
