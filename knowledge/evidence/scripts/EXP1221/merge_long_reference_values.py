"""Add checked scalar headers without giving the long operands an end offset."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def main(source,output):
    wanted=defaultdict(list)
    rows=json.loads(lzma.decompress(source.read_bytes()))["rows"]
    for r in rows:
        a,t,b,v=r["prefix"],r["tag"],r["body"],r["value"]
        assert t==a+16 and b==t+2 and v==b+6 and not r["scalarShiftHits"]
        group=wanted[r["file"][:8],r["stream"],None]
        for s,z,f in ((a,a+4,"tokenMarker"),(a+4,t,"tokenPrefixUnknown"),
                      (t,b,"dimensionClass"),(b,v,"dimensionPrefixUnknown"),(v,v+8,"dimensionValueF64")):
            group.append((s,z,"compiledOperand."+f,1221,("outside",)))
        if q:=r["literalHandleEnd"]:
            group.append((v+8,q,"compiledOperand.literalHandleClass",1221,("outside",)))
    ledger={(d,i):v for d,i,v in read(186,"ledger") if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,"delta") if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1221]
    counts=json.loads((BASE/"EXP1220"/"counts.json").read_text())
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
            assert kind=="Config-N"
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
    counts["remainingConfigN"]-=n
    counts["extractedExplicitUnknown"]+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
