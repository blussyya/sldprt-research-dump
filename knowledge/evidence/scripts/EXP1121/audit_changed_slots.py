"""Recheck changed streams against the previously closed original atlas."""
from collections import Counter
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1118'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,read


def audit(before):
    old=json.loads(before.read_text())
    prior=json.loads((BASE/'EXP1118'/'counts.json').read_text())
    expected=json.loads((BASE/'EXP1121'/'counts.json').read_text())
    totals=old['totals']
    assert totals['physicalCount']==217
    for scale in ('extracted','expanded'):
        assert totals[scale+'Outside']==prior['remainingBytes'][scale]
        assert totals[scale+'ExplicitUnknown']==prior[scale+'ExplicitUnknown']
    wanted={(d,i):r for d,i,j,r in checked(1121,'delta') if j is None}
    assert wanted and all(d and isinstance(i,int) for d,i in wanted)
    ledger={(d,i):r for d,i,r in read(186,'ledger') if (d,i) in wanted}
    layers=[]
    for n in A.ATLAS_DELTAS:
        kept={(d,i):r for d,i,j,r in checked(n,'delta') if j is None and (d,i) in wanted}
        if kept:
            layers.append(kept)
    delta=Counter()
    removed=0
    streams=0
    for h,(_,_,_,_,ss) in read(186,'atlas').items():
        for i,(kind,size,_) in enumerate(ss):
            key=h[:8],i
            if key not in wanted:
                continue
            assert kind=='Config-N'
            rows=ledger.pop(key)
            for layer in layers:
                if key in layer:
                    rows=merge(rows,layer[key],size)
            patch=wanted.pop(key)
            for a,b,label,_,was in patch:
                assert A.labelled_unknown(was) and not A.labelled_unknown(label)
                delta[label]+=b-a
                removed+=b-a
            new=merge(rows,patch,size)
            for archive in (rows,new):
                start=0
                for a,b,label,*_ in archive:
                    assert start==a<b<=size
                    start=b
                assert start==size
            assert sum(b-a for a,b,l,*_ in rows if l=='outside')==sum(b-a for a,b,l,*_ in new if l=='outside')
            assert sum(b-a for a,b,l,*_ in rows if A.labelled_unknown(l))-sum(b-a for a,b,l,*_ in new if A.labelled_unknown(l))==sum(b-a for a,b,*_ in patch)
            streams+=1
    assert not ledger and not wanted
    assert dict(delta)==expected['refinedByLabel']
    assert removed==expected['refinedExtractedBytes']
    assert totals['extractedOutside']==expected['remainingBytes']['extracted']
    assert totals['extractedExplicitUnknown']-removed==expected['extractedExplicitUnknown']
    print(json.dumps(dict(previous=totals,changedStreams=streams,labels=delta,unknownRemoved=removed,
                          extractedUnknown=totals['extractedExplicitUnknown']-removed),sort_keys=True,indent=2))


if __name__=='__main__':
    audit(Path(sys.argv[1]))
