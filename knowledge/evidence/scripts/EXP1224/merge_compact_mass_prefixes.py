"""Locate bounded CMgr prefixes and mass fields checked against the partition."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent
FIELDS=("centroidX","centroidY","centroidZ","volume","area","massNormalization","inertiaXX",
        "inertiaYY","inertiaZZ","inertiaXY","inertiaXZ","inertiaYZ")


def main(source,output):
    data=json.loads(lzma.decompress(source.read_bytes()))
    wanted=defaultdict(set)
    for r in data["rows"]:
        if not r["passes"]:
            continue
        a=r["at"]
        p=a-28
        w=wanted[r["file"][:8],r["stream"],None]
        for x,z,name in ((0,4,"firstEmptyCString"),(4,8,"minusOneUnknown"),
                         (8,12,"flagUnknown"),(12,16,"secondEmptyCString"),
                         (16,28,"threeWordsUnknown")):
            w.add((p+x,p+z,"massPrefix."+name,1224,("outside",)))
        for j,k in enumerate(FIELDS):
            w.add((a+8*j,a+8*(j+1),"massRecord."+k,1224,("outside",)))
    ledger={(d,i):v for d,i,v in read(186,"ledger") if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,"delta") if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1224]
    counts=json.loads((BASE/"EXP1222"/"counts.json").read_text())
    adds=Counter()
    conflicts=defaultdict(Counter)
    result=[]
    for h,(_,_,_,_,streams) in read(186,"atlas").items():
        for i,(kind,length,_) in enumerate(streams):
            d=h[:8]
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=="CMgr"
            cur=ledger.pop((d,i))
            for layer in prior:
                if patch:=layer.pop(key,None):
                    cur=merge(cur,patch,length)
            out=plan(cur,terms,conflicts)
            if out:
                result.append([*key,out])
            for a,z,k,_,old in out:
                assert old=="outside"
                adds[k]+=z-a
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    unknown=sum(v for k,v in adds.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=n,newExplicitUnknownBytes=unknown,byLabel=adds,
                  affectedStreams=len(result),conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    counts["remainingBytes"]["extracted"]-=n
    counts["remainingCMgr"]-=n
    counts["extractedExplicitUnknown"]+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
