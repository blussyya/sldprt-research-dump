"""Map the checked two-word suffix without resolving aliases from candidate bytes."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('prior',B/'EXP1147'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def main(delta,evidence):
    W=defaultdict(set)
    total=0
    for r in json.loads(lzma.decompress(evidence.read_bytes())):
        if not r['witnesses']:continue
        v,=r['witnesses']
        for q in v['checks']:
            if len(q['complete'])!=1:continue
            for s in q['suffix']:
                if not s['exact']:continue
                assert s['choices']==[s['archive']]
                total+=1
                at=s['at']
                h,i=r['file'][:8],r['stream']
                for j,off in enumerate((20,24),6):
                    W[h,i,None].add((at+off,at+off+4,'countedChamfer.nativeIntegerWord'+str(j)))
    assert total==50
    previous=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')if j is None and (d,i,j)in W}
              for n in A.ATLAS_DELTAS]
    ledger={(d,i):r for d,i,r in read(186,'ledger')if (d,i,None)in W}
    counts=json.loads((B/'EXP1147'/'counts.json').read_text())
    additions,refinements,conflicts,patch=Counter(),Counter(),defaultdict(Counter),[]
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,size,_)in enumerate(streams):
            key=h[:8],i,None
            if not (r:=W.pop(key,())):continue
            assert kind=='Config-N-ResolvedFeatures'
            spans=ledger[h[:8],i]
            for d in previous:
                if old:=d.get(key):
                    spans=merge(spans,old,size)
            allowed=tuple({'outside',*(k for _,_,k,*_ in spans if A.labelled_unknown(k))})
            chosen=plan(spans,[(a,z,k,1148,allowed)for a,z,k in r],conflicts)
            if chosen:patch.append([*key,chosen])
            for a,z,k,_,old in chosen:
                if old!='outside':assert A.labelled_unknown(old)
                (additions if old=='outside'else refinements)[k]+=z-a
    assert not W
    n=sum(additions.values());ref=sum(refinements.values())
    counts.update(newExtractedBytes=n,refinedExtractedBytes=ref,byLabel=additions,refinedByLabel=refinements,
                  affectedStreams=len(patch),conflicts=conflicts,byStream={'Config-N-ResolvedFeatures':n},
                  deltaSHA256=write(delta,sorted(patch)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']-=ref
    print(json.dumps(counts,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
