"""Map the checked short bounding-box fields and retain unsupported values."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1077'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(prefix,native):
    out=defaultdict(set)
    proven={(f['file'],f['stream'],r['at'])
            for f in json.loads(lzma.decompress(native.read_bytes()))
            for r in f['rows'] if r.get('matches')}
    for f in json.loads(lzma.decompress(prefix.read_bytes())):
        key=f['file'][:8],f['stream'],None
        for r in f['rows']:
            a=r['at']
            addr=(f['file'],f['stream'],a)
            assert r['count']==0 and r['validFooter'] and not r['shifted']
            fields=[(a-16,a-12,'saveCodeCopy'),(a-12,a,'prefixWordsUnknown'),
                    (a,a+2,'shortClassTagUnknown'),(a+2,a+6,'leadOne'),
                    (a+38,a+46,'twoWordsUnknown'),(a+46,a+48,'emptyListCount'),
                    (a+48,a+52,'zeroFooter')]
            if addr in proven or r['matchingLiterals']:
                fields.extend([(a+6,a+30,'centerMetres'),(a+30,a+38,'diagonalMetres')])
            else:
                fields.append((a+6,a+38,'fourScalarsUnknown'))
            for start,stop,role in fields:
                out[key].add((start,stop,'shortFeatureBox.'+role,1079,('outside',)))
    return out


def main(delta,prefix,native):
    wanted=requests(prefix,native)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    prev=[{(d,i,j):r for d,i,j,r in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    counts=json.loads((B/'EXP1077'/'counts.json').read_text())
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
