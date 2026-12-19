"""Record the checked short header without assigning the adjacent vector meanings."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1132'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def main(delta):
    source=B/'EXP1135'/'cap-comparisons.json.xz'
    W=defaultdict(set)
    for r in json.loads(lzma.decompress(source.read_bytes())):
        h,i,q=r['file'][:8],r['stream'],r['header']
        assert r['directionAt']==q+10 and len(r['checks'])==1 and r['checks'][0]['error']<=1e-9
        fields=[(q-2,q,'shortTag'),(q,q+10,'headUnknown'),
                (q+10,q+11,'directionByte'),(q+11,q+16,'middleUnknown'),
                (q+16,q+20,'mode'),(q+20,q+24,'companionWordUnknown'),
                (r['depthAt'],r['depthAt']+8,'depthMetres')]
        fields.extend((p,p+8,'startOffsetMetres')for p in r['offsetAt'])
        W[h,i,None].update((a,z,'shortBlindExtrusion.'+label)for a,z,label in fields)
    prev=[{(d,i,j):sp for d,i,j,sp in checked(n,'delta') if j is None and (d,i,j)in W}
          for n in A.ATLAS_DELTAS]
    ledger={(d,i):sp for d,i,sp in read(186,'ledger') if (d,i,None)in W}
    counts=json.loads((B/'EXP1132'/'counts.json').read_text())
    out,added,refined,conflicts=[],Counter(),Counter(),defaultdict(Counter)
    unknown=0
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,size,_)in enumerate(streams):
            key=h[:8],i,None
            if not (raw:=W.pop(key,())):
                continue
            assert kind=='Config-N-ResolvedFeatures'
            spans=ledger[h[:8],i]
            for layer in prev:
                if old:=layer.get(key):
                    spans=merge(spans,old,size)
            unknowns={p for _,_,p,*_ in spans if A.labelled_unknown(p)}
            req=[(a,z,label,1137,('outside',*sorted(unknowns))
                  if not A.labelled_unknown(label)else ('outside',))for a,z,label in raw]
            chosen=plan(spans,req,conflicts)
            if chosen:
                out.append([*key,chosen])
            for a,z,label,_,old in chosen:
                size=z-a
                (added if old=='outside'else refined)[label]+=size
                unknown+=size*(A.labelled_unknown(label)-A.labelled_unknown(old))
    assert not W
    n=sum(added.values())
    counts.update(newExtractedBytes=n,refinedExtractedBytes=sum(refined.values()),
                  byLabel=added,refinedByLabel=refined,conflicts=conflicts,
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(out),
                  deltaSHA256=write(delta,sorted(out)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
