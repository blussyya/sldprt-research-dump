"""Locate verified sketch keys without assigning the intervening feature bytes."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def main(source,lines,arcs,output):
    rows=load(source)["rows"]
    matches=set()
    for r in load(lines):
        assert r["extrude"]==61
        pairs=[p for s in r["states"] for p in s["paired"] if p["matches"]]
        assert len(pairs)==1
        p,=pairs
        left,right=p["choice"]
        assert left["alternate"] and not left["first"] and right["first"] and not right["alternate"]
        assert not p["alternatedLengthMatches"]
        matches.add((r["file"][:8],r["stream"],r["refs"][0]))
    circle=load(arcs)["rows"]
    arc_scope={(r["file"],r["stream"],r["at"]) for r in circle}
    assert matches.isdisjoint(arc_scope)
    desired=defaultdict(set)
    for r in rows:
        h,i,a,z=r["file"][:8],r["stream"],r["start"],r["nextTag"]
        assert r["form"]==z-a
        if r["form"]==532:
            assert (h,i,a) in arc_scope and r["firstKey"]==r["lastKey"]
        else:
            assert (h,i,a) in matches
        group=desired[h,i,None]
        for p,q,k in ((a,a+4,"firstSegmentNumber"),(z-18,z-14,"closingSketchId"),
                      (z-14,z-10,"savedSecondCopy"),(z-10,z-6,"closingSegmentNumber"),
                      (z-6,z-2,"tailZeroWordUnknown"),(z-2,z,"nextShortTagUnknown")):
            group.add((p,q,"legacySketchSuffix."+k,1222,("outside",)))
    assert len(rows)==len(matches)+len(arc_scope)
    ledger={(d,i):v for d,i,v in read(186,"ledger") if (d,i,None) in desired}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,"delta") if (d,i,j) in desired}
           for n in ATLAS_DELTAS if n!=1222]
    counts=json.loads((BASE/"EXP1221"/"counts.json").read_text())
    adds=Counter()
    conflicts=defaultdict(Counter)
    result=[]
    for h,(_,_,_,_,streams) in read(186,"atlas").items():
        for i,(kind,length,_) in enumerate(streams):
            d=h[:8]
            key=d,i,None
            terms=desired.pop(key,None)
            if not terms:
                continue
            assert kind=="Config-N-ResolvedFeatures"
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
    assert not desired and not ledger and not any(prior)
    n=sum(adds.values())
    unknown=sum(v for k,v in adds.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=n,newExplicitUnknownBytes=unknown,byLabel=adds,
                  affectedStreams=len(result),conflicts=conflicts,deltaSHA256=write(output,sorted(result)))
    counts["remainingBytes"]["extracted"]-=n
    counts["remainingResolvedFeatures"]-=n
    counts["extractedExplicitUnknown"]+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
