"""Map bounded operands and typed continuation without interpreting opaque bodies."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def desired_ranges(source):
    selections=defaultdict(set)
    proof=json.loads(lzma.decompress(source.read_bytes()))
    for r in proof["rows"]:
        key=(r["file"][:8],r["stream"],None)

        def mark(a,z,label):
            assert a<=z
            if a<z:
                selections[key].add((a,z,"compiledBoundary."+label,1225,("outside",)))

        a,t,z=r["tag"],r["text"],r["end"]
        if r["kind"]=="long":
            assert t>a+16 and z>t
            mark(a+16,t,"longBodyUnknown")
            mark(t,z,"longReferenceText")
        meta={z:r["firstReferenceMeta"]}
        refs=iter(r["suffixReferenceMeta"])
        for k,tag,txt,end,role in r["followingTokens"]:
            if role=="reference":
                meta[end]=next(refs)
        assert next(refs,None) is None

        def prefix(p,end,last_width):
            assert end==p+16
            data=meta.get(p)
            if data is None:
                mark(p,end,"valueOrOperatorBridgeUnknown")
                return
            a,b,c,k=data
            if a==1 and c-b==last_width and k in (0,1,7):
                mark(p,p+4,"referenceBridgeKind")
                mark(p+4,p+12,"referenceCodeUnitSpan")
                mark(p+12,end,"referenceFlagsUnknown")
            else:
                mark(p,end,"referenceBridgeUnknown")

        width=(z-t-4)//2
        for k,tag,txt,end,role in r["followingTokens"]:
            assert tag==z+16 and tag<txt<end
            prefix(z,tag,width)
            label=role if role in ("number","operator") else "reference"
            if label=="reference":
                mark(tag,txt,"followingReferenceBodyUnknown")
            else:
                mark(tag,txt,label+"Class")
            mark(txt,end,label+"Text")
            z=end
            width=(end-txt-4)//2
        footer,text,end=r["footer"]
        assert footer==z
        prefix(footer,text,width)
        mark(text,end,"fullRightSideText")
    return selections


def main(source,output):
    wanted=desired_ranges(source)
    ledger={(d,i):v for d,i,v in read(186,"ledger") if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,"delta") if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1225]
    counts=json.loads((BASE/"EXP1224"/"counts.json").read_text())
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
            terms=sorted(terms)
            assert all(k[1]<=v[0] for k,v in zip(terms,terms[1:]))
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
