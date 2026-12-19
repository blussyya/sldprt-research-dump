"""Check complete native tuples and require a unique type without shifted matches."""
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import sys

WIDTH={40:2,47:2,72:1,74:1,77:1,81:3,83:3}
ZERO=2


def main(candidates, witnesses, output, proof):
    a=json.loads(candidates.read_text())['rows']
    b=json.loads(witnesses.read_text())['rows']
    key=lambda q:(q['file'],q['stream'],q['at'])
    assert [key(q)for q in a]==[key(q)for q in b]
    counts=Counter()
    shapes=Counter()
    files=set()
    codes=set()
    verified=[]
    for q,r in zip(a,b):
        room=q['outsideEnds']-q['keyAt']
        hits=[]
        for j,hh in enumerate(r['tests']):
            m=defaultdict(set)
            for h in hh:
                t=h['nativeType']
                w=WIDTH.get(t)
                if w is None or room<4*w:
                    continue
                for word in h['observedTuples']:
                    v=tuple(map(int,word.split(':')))
                    if len(v)>=w and v[:w]==tuple(q['words'][j][:w]):
                        m[t,w].add((h['nativeBody'],h['nativeFace']))
            hits.append(m)
        counts['checked']+=1
        counts['hasNativeOwner']+=bool(r['owned'])
        if not hits[ZERO]:
            continue
        counts['atLeastOneFullTuple']+=1
        shift=any(q for j,q in enumerate(hits) if j!=ZERO)
        if shift:
            counts['matchesAShift']+=1
            continue
        if len(hits[ZERO])!=1:
            counts['multipleTypes']+=1
            continue
        (typ,width),target=next(iter(hits[ZERO].items()))
        counts['exactUniqueType']+=1
        counts['singleFaceAndBody']+=len(target)==1
        counts['verifiedWords']+=width
        shapes[str(typ)]+=1
        files.add(q['file'])
        codes.add(q['code'])
        verified.append([q['file'][:8],q['stream'],q['keyAt'],typ,width,q['words'][ZERO][:width],sorted(target)])
    out=json.dumps(verified,separators=(',',':')).encode()
    proof.write_bytes(lzma.compress(out))
    output.write_text(json.dumps(dict(counts=counts,byNativeType=shapes,files=len(files),saveCodes=sorted(codes),
        proofSHA256=hashlib.sha256(out).hexdigest()),indent=1,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
