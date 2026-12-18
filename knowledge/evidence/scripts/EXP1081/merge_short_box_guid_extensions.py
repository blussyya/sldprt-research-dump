"""Map optional short-box GUID extensions without overwriting earlier references."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1079'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(prefix,native):
    out=defaultdict(set)
    proven={(r['file'],r['stream'],r['box'])
            for r in json.loads(lzma.decompress(native.read_bytes()))
            if r['hits'] and len({tuple(x[3:6]) for x in r['hits']})==1}
    for r in json.loads(lzma.decompress(prefix.read_bytes()))['rows']:
        if not r['token']:
            continue
        a=r['box']+52
        addr=r['file'],r['stream'],r['box']
        key=r['file'][:8],r['stream'],None
        assert r['spacer']==[0,0] and r['ownerAt']==a+82
        label='nativeBodyGuid' if addr in proven else 'guidOwnerUnknown'
        for start,stop,role in ((a,a+4,'countedGuidPrefix'),(a+4,a+76,label),(a+76,a+82,'zeroTrailerUnknown')):
            out[key].add((start,stop,'shortBoxGuid.'+role,1081,('outside',)))
    return out


def main(delta,prefix,native):
    wanted=requests(prefix,native)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    prev=[{(d,i,j):r for d,i,j,r in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    counts=json.loads((B/'EXP1079'/'counts.json').read_text())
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
