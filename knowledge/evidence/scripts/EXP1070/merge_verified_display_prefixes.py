"""Map the checked typed display lengths and rotation fields."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1066'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(source):
    out=defaultdict(set)
    for r in json.loads(lzma.decompress(source.read_bytes()))['rows']:
        h,i,c,q,start,typed,owner,kind,name,literal,matched,shifted,width,rotation,rotShift,axis=r
        assert not shifted and not rotShift
        key=h[:8],i,None
        if matched:
            out[key].add((typed,typed+8,'typedDisplay.lengthMetres',1070,('outside',)))
        if rotation:
            assert width=='wide'
            out[key].add((q-129,q-57,'typedDisplay.prefixRotation',1070,('outside',)))
    return out


def main(delta,source):
    wanted=requests(source)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    prev=[{(d,i,j):r for d,i,j,r in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    counts=json.loads((B/'EXP1066'/'counts.json').read_text())
    conflicts=defaultdict(Counter)
    adds=Counter()
    patch=[]
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,size,_)in enumerate(streams):
            key=h[:8],i,None
            if not(w:=wanted.pop(key,None)):
                continue
            assert kind=='Config-N-ResolvedFeatures'
            span=ledger[h[:8],i]
            for layer in prev:
                if (old:=layer.get(key)):
                    span=merge(span,old,size)
            selected=plan(span,w,conflicts)
            if selected:
                patch.append([*key,selected])
            for a,z,label,_,before in selected:
                assert before=='outside'
                adds[label]+=z-a
    assert not wanted
    n=sum(adds.values())
    counts.update(newExtractedBytes=n,byLabel=adds,conflicts=conflicts,
                  deltaSHA256=write(delta,sorted(patch)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=sum(n for label,n in adds.items()if A.labelled_unknown(label))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
