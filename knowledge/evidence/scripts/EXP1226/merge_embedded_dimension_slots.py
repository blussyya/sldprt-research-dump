"""Refine bounded equation bytes for independently checked sketch handles."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent
PRIOR=("outside","compiledBoundary.longBodyUnknown","compiledBoundary.followingReferenceBodyUnknown")


def requests(source):
    proof=json.loads(lzma.decompress(source.read_bytes()))
    wanted=defaultdict(set)
    for r in proof["rows"]:
        active=[q for q in r["candidates"] if q["namedValueExact"] and q["geometryTypes"] and q["flag"]==0]
        for a0 in active:
            prior=[q for q in r["candidates"] if q["end"]+34==a0["at"] and q["flag"]==1
                   and not q["namedValueExact"] and q["type"]==a0["type"]
                   and q["relSlots"]==a0["relSlots"] and q["geometryTypes"]==a0["geometryTypes"]]
            assert len(prior)<=1
            for q in (a0,*prior):
                a,p,n,x,o,z=(q[k] for k in ("at","parameterEnd","nameEnd","valueAt","slotPrefix","end"))
                first=q["handles"][0][0]
                assert a<p<n<x<o<first<z and r["start"]<a<z<r["end"]
                assert q["shiftedReads"]==q["shiftedValue"]==0
                group=wanted[r["file"],r["stream"],None]

                def mark(begin,end,label):
                    assert begin<=end
                    if begin<end:
                        group.add((begin,end,"embeddedDimension."+label,1226,PRIOR))

                mark(a,a+2,"dimensionShortTag")
                mark(a+2,a+6,"bodyWordUnknown")
                mark(a+6,p,"parameterClass")
                mark(p,p+2,"parameterNameTag")
                mark(p+2,n,"parameterName")
                mark(n,x,"valueLeadUnknown")
                mark(x,x+8,"compiledLengthValue" if q is a0 else "alternateValueUnknown")
                mark(x+8,o,"typeLeadUnknown")
                mark(o,o+4,"dimensionMode")
                mark(o+4,o+6,"handleCount")
                mark(o+6,o+8,"variantWord")
                mark(o+8,first,"handleLeadUnknown")
                for (beg,tag_end,end),(_,slot) in zip(q["handles"],q["relSlots"]):
                    mark(beg,tag_end,"handleClassTag")
                    if slot is not None:
                        mark(tag_end,tag_end+2,"sketchSlot")
                        mark(tag_end+2,end,"remainingHandleBytesUnknown")
                    else:
                        mark(tag_end,end,"emptyHandleBytesUnknown")
    return wanted


def main(source,output):
    wanted=requests(source)
    ledger={(d,i):v for d,i,v in read(186,"ledger") if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,"delta") if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1226]
    counts=json.loads((BASE/"EXP1225"/"counts.json").read_text())
    counts.pop("newExplicitUnknownBytes",None)
    adds,refs=Counter(),Counter()
    conflicts=defaultdict(Counter)
    result=[]
    unknown=0
    for h,(_,_,_,_,streams) in read(186,"atlas").items():
        for i,(kind,length,_) in enumerate(streams):
            d=h[:8]
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=="Config-N"
            cur=ledger.pop((d,i))
            for layer in prior:
                if patch:=layer.pop(key,None):
                    cur=merge(cur,patch,length)
            terms=sorted(terms)
            assert all(a[1]<=b[0] for a,b in zip(terms,terms[1:]))
            out=plan(cur,terms,conflicts)
            if out:
                result.append([*key,out])
            for a,z,k,_,old in out:
                b=z-a
                (adds if old=="outside" else refs)[k]+=b
                unknown+=b*(labelled_unknown(k)-labelled_unknown(old))
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    counts.update(newExtractedBytes=n,refinedExtractedBytes=sum(refs.values()),explicitUnknownChange=unknown,
                  byLabel=adds,refinedByLabel=refs,affectedStreams=len(result),conflicts=conflicts,
                  deltaSHA256=write(output,sorted(result)))
    counts["remainingBytes"]["extracted"]-=n
    counts["remainingConfigN"]-=n
    counts["extractedExplicitUnknown"]+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
