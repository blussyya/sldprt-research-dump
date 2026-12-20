"""Locate archive line windows with an exact native replay witness."""
import json
from pathlib import Path
import sys

base, proof = map(Path, sys.argv[1:])
sys.path.insert(0,str((base/"EXP1629").resolve()))
import coverage as P
wanted={}
for q in json.loads(proof.read_text()):
    candidates=[p for p in q['pair'] if p.get('member')!=0 and p['type']=='LINE' and p['measures']
                and p['measures']['step'] and p['measures']['lengthSquaredExact']
                and p['measures']['parallel'] and p['measures']['onLine']==[True,True]]
    if not candidates:
        continue
    assert len(q['windows'])==1
    assert not any(p['primary'] for p in candidates)
    ids={(p['section'],p['body'],p['edge'],p['spacing']) for p in candidates}
    assert len(ids)==1
    wanted[q['file'],q['stream']]=(q,q['windows'][0]['pointAt'])
assert len(wanted)==5
lookup={(h[:8],i):(h,size) for h,(_,_,_,_,ss) in P.read(186,'atlas').items()
        for i,(fam,size,_) in enumerate(ss) if fam=='Config-N-ResolvedFeatures' and (h,i) in wanted}
assert len(lookup)==len(wanted)
led={(h,i):r for h,i,r in P.read(186,'ledger') if (h,i) in lookup}
for exp in P.ATLAS_DELTAS:
    for h,i,j,d in P.checked(exp,'delta'):
        if j is None and (h,i) in lookup:
            led[h,i]=P.merge(led[h,i],d,lookup[h,i][1])
out=[]
for (h,i),(q,a) in sorted(wanted.items()):
    for start,stop,role in [(a-8,a,'lengthMetresF64'),(a,a+24,'startXYZMetresF64'),(a+24,a+48,'directionXYZF64')]:
        for x,y,status in led[h[:8],i]:
            lo,hi=max(x,start),min(y,stop)
            if lo<hi:
                out.append([h,i,q['code'],lo,hi,'archivedLineWindow.'+role,status])
assert sum(hi-lo for _,_,_,lo,hi,_,tag in out if tag=='outside')==280
print(json.dumps(out,separators=(',',':')))
