"""Map only the two signed displacement vectors checked against the native loops."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1130'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def main(delta, source, loops):
    data=load(source)
    native=load(loops)['native']
    cases=[q for r in native for q in r['checks']]
    assert len(cases)==3612 and all(q['nativeF32Exact'] and q['direct']<=1e-9 for q in cases)
    h,={d['file']for d in data}
    assert len(data)==4
    prior=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')if j is None and d==h[:8]}
           for n in A.ATLAS_DELTAS]
    base={(d,i):rows for d,i,rows in read(186,'ledger')if d==h[:8]}
    atlas=read(186,'atlas')[h][-1]
    counts=json.loads((BASE/'EXP1130'/'counts.json').read_text())
    add,refine,overlap=Counter(),Counter(),defaultdict(Counter)
    out=[]
    for d in data:
        i=d['stream']
        kind,size,_=atlas[i]
        assert kind=='Config-N-ResolvedFeatures'
        assert d['deltaError']<=1e-12 and d['sameVector'] and not any(d['shifted'])
        k=h[:8],i,None
        R=base[k[:2]]
        for layer in prior:
            if rows:=layer.get(k):
                R=merge(R,rows,size)
        labels=tuple({'outside',*(t for _,_,t,*_ in R if A.labelled_unknown(t))})
        proposed=[(p,p+24,'extrusion.signedDisplacementCopyMetres',1132,labels)for p in d['vectorAt']]
        selected=plan(R,proposed,overlap)
        out.append([*k,selected])
        for a,z,l,_,old in selected:
            if old=='outside':
                add[l]+=z-a
            else:
                assert A.labelled_unknown(old)
                refine[l]+=z-a
    n,r=sum(add.values()),sum(refine.values())
    counts.update(newExtractedBytes=n,refinedExtractedBytes=r,byLabel=add,refinedByLabel=refine,
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(out),conflicts=overlap,
                  deltaSHA256=write(delta,out))
    counts.pop('strongKeyComparisons',None)
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']-=r
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
