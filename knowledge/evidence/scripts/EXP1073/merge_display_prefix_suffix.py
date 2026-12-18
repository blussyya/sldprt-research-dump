"""Map the checked numeric suffix of the typed display prefix."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1070'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(prefix,native):
    out=defaultdict(set)
    bound={(r['file'],r['stream'],r['q'])
           for r in json.loads(native.read_text())
           if r['forms'].get('forward.negativeBefore')}
    for h,i,c,q,width,finite,nonzero,unit,shifted in json.loads(prefix.read_text())['rows']:
        assert finite and unit and not shifted
        key=h[:8],i,None
        label='typedDisplay.prefixFrameOriginMetres' if (h,i,q) in bound else 'typedDisplay.prefixVectorUnknown'
        out[key].add((q-57,q-33,label,1073,('outside',)))
        out[key].add((q-33,q-25,'typedDisplay.prefixUnitWord',1073,('outside',)))
    return out


def main(delta,prefix,native):
    wanted=requests(prefix,native)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    prev=[{(d,i,j):r for d,i,j,r in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    counts=json.loads((B/'EXP1070'/'counts.json').read_text())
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
