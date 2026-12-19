"""Locate the release prefix and the remaining copied-name form of the block."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def annotations(source):
    wanted=defaultdict(set)
    for r in json.loads(lzma.decompress(source.read_bytes()))["rows"]:
        h,i,p=r["file"],r["stream"],r["p"]
        x, first=r["a"],p-r["u"]
        assert first-x==95

        def mark(a,z,label):
            if a<z:
                wanted[h,i,None].add((a,z,"parameterRelease."+label,1220,("outside",)))

        mark(x,x+4,"savedRelease")
        mark(x+4,x+8,"zeroU32Unknown")
        mark(x+8,x+12,"flagU32Unknown")
        mark(x+12,x+48,"zeroWordsUnknown")
        mark(x+48,first,"preValueBytesUnknown")
        if not r["new"]:
            continue
        marks=[(-r["u"],-r["u"]+8,"preOneF64Unknown"),
               (-r["v"],-r["v"]+8,"negativeOneF64Unknown"),
               (-r["w"],-r["w"]+12,"preMarkerUnknown"),
               (0,4,"emptyCString"),(4,28,"threeF64Unknown"),
               (62,70,"oneF64Unknown"),(120,128,"oneF64Unknown")]
        if r["tail"]:
            marks.append((176,184,"tailPairUnknown"))
        cursor=marks[0][0]
        for a,z,name in marks:
            assert cursor<=a<z and p+z<=r["z"]
            mark(p+cursor,p+a,"interveningUnknown")
            mark(p+a,p+z,name)
            cursor=z
    return wanted


def main(source,output):
    wanted=annotations(source)
    ledger={(d,i):v for d,i,v in read(186,"ledger") if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,"delta") if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1220]
    counts=json.loads((BASE/"EXP1219"/"counts.json").read_text())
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
            assert kind=="Config-N-ResolvedFeatures"
            cur=ledger.pop((d,i))
            terms=sorted(terms)
            assert all(a[1]<=b[0] for a,b in zip(terms,terms[1:]))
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
    counts["remainingResolvedFeatures"]-=n
    counts["extractedExplicitUnknown"]+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
