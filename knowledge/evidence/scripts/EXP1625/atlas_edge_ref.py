"""Check the exact current atlas ranges of the unique native edge joins."""
import json
from pathlib import Path
import sys

S, proof = map(Path, sys.argv[1:])
sys.path.insert(0,str((S/"EXP1624").resolve()))
import coverage as P
wanted={}
for q in json.loads(proof.read_text()):
    pairs=[p for p in q["pair"] if p["shift"]==[0,0]]
    exact={(p["spacing"],p["section"],p["body"],p["edge"],p["type"],p["finite"]) for p in pairs}
    if len(exact)!=1:
        continue
    spacing,section,body,edge,kind,finite=exact.pop()
    if (q["kind"],kind,finite) not in {("moLineRef_w","LINE",True),("moCircleRef_w","CIRCLE",False)}:
        continue
    wanted[q["file"],q["stream"]]=(q,spacing)
assert len(wanted)==3
lookup={(h[:8],i):(h,size) for h,(_,_,_,_,ss) in P.read(186,"atlas").items()
        for i,(fam,size,_) in enumerate(ss) if fam=="Config-N-ResolvedFeatures" and (h,i) in wanted}
assert len(lookup)==len(wanted)
led={(h,i):r for h,i,r in P.read(186,"ledger") if (h,i) in lookup}
for exp in P.ATLAS_DELTAS:
    for h,i,j,d in P.checked(exp,"delta"):
        if j is None and (h,i) in lookup:
            led[h,i]=P.merge(led[h,i],d,lookup[h,i][1])
out=[]
for (h,i),(q,spacing) in sorted(wanted.items()):
    points=[q["record"],q["record"]+spacing]
    if q["kind"]=="moCircleRef_w":
        points.extend([q["record"]+52,q["record"]+76])
    roles=["featureId","savedSecond","nativeWord5"]
    for k in points:
        for d,role in zip((8,12,16),roles):
            at=k+d
            zone,=[(a,b,label)for a,b,label in led[h[:8],i] if a<=at<at+4<=b]
            out.append([h,i,q["code"],at,at+4,"edgeReference.face"+role[0].upper()+role[1:],zone[2]])
print(json.dumps(out,separators=(",",":")))
