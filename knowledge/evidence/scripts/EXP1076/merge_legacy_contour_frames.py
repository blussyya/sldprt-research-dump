"""Map the checked legacy contour frame, retaining unknown fields."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1073'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(prefix,native):
    out=defaultdict(set)
    lines=set()
    for r in json.loads(lzma.decompress(native.read_bytes())):
        if r.get('nativeGroups',{}).get('colMinus',{}).get('facesWithEveryLine',0):
            lines.add((r['file'],r['stream'],r['pose']))
    for r in json.loads(lzma.decompress(prefix.read_bytes()))['rows']:
        s,p=r['anchor'],r['pose']
        frame=(r['file'],r['stream'],p)
        key=r['file'][:8],r['stream'],None
        assert p==s+184 and not r['shifted']
        bound=frame in lines or r['matchingPlanes'] or any(x[1] for x in r['otherCopies'])
        for a,z,role in (
            (s,s+8,'sentinels'),
            (s+8,s+12,'counterUnknown'),
            (s+12,s+16,'saveCodeCopy'),
            (s+16,s+24,'reservedWordsUnknown'),
            (s+24,s+56,'fourSignedScalarsUnknown'),
            (p,p+1,'rotationFlag'),
            (p+1,p+73,'rotation'),
            (p+73,p+97,'inverseOriginMetres' if bound else 'vectorUnknown'),
            (p+97,p+105,'unitWord'),
        ):
            out[key].add((a,z,'legacyContourFrame.'+role,1076,('outside',)))
    return out


def main(delta,prefix,native):
    wanted=requests(prefix,native)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    prev=[{(d,i,j):r for d,i,j,r in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    counts=json.loads((B/'EXP1073'/'counts.json').read_text())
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
