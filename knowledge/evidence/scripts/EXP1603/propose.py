"""Place the four corroborated words, not the whole name frame."""
from collections import defaultdict
from pathlib import Path
import json
import sys

scope,native,sibling=map(Path,sys.argv[1:4])
W={(h,i,c,a,z)for g in json.loads(scope.read_text()) for h,i,c,a,z in g["rows"]}
A=json.loads(native.read_text())
F=defaultdict(list)
for q in A:
    F[q["file"],tuple(q["leftName"]),tuple(q["rightName"])].append(q)
def siblings(q):
    return [z for z in F[q["file"],tuple(q["leftName"]),tuple(q["rightName"])] if q["config"]!=z["config"]]
Sib=[dict(file=q["file"],stream=q["stream"],start=q["start"],config=q["config"],
          positiveConfigs=sorted({z["config"] for z in siblings(q) if z["positive"]}),
          refusingConfigs=sorted({z["config"] for z in siblings(q) if not z["positive"]})) for q in A]
out=[]
for q in A:
    if not q["positive"]:continue
    h,i,c,a,z=(q[k] for k in ("file","stream","saveCode","start","end"))
    assert (h,i,c,a,z) in W and not any(q["controls"].values())
    assert all([x["names"][0][0],x["names"][1][0]]==[74,83] and len(x["edges"][0])==4 for x in q["positive"])
    out.append([h[:8],i,c,[[a,a+4,"pairedTopologyName.leftFaceOrdinalLE32"],
                       [a+12,a+16,"pairedTopologyName.rightFeatureIdLE32"],
                       [a+16,a+20,"pairedTopologyName.rightSavedSecondLE32"],
                       [a+20,a+24,"pairedTopologyName.rightFaceOrdinalLE32"]]])
sibling.write_text(json.dumps(Sib,separators=(",",":"),sort_keys=True)+"\n")
print(json.dumps(out,separators=(",",":"),sort_keys=True))
