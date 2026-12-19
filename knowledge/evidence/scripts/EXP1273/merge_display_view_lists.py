"""Place the checked DisplayLists rows without moving prior ranges."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def placements(doc):
    h=doc['file']
    c=doc['countAt']
    yield (c,c+4,'count')
    last=c+4
    for r in doc['rows']:
        a,e,t,z,q,p,x,k=(r[n] for n in ('rowAt','firstEnd','secondAt','secondEnd','vectorAt','scaleAt','thirdAt','end'))
        if last!=a:
            assert a-last==4
            yield (last,a,'interRowUnknown')
        yield (a,e,'annotationName' if r['annotationID'] else 'firstTextUnknownReference')
        yield (e,e+4,'annotationViewID' if r['annotationID'] else 'annotationViewIDUnknown')
        yield (e+4,t,'afterAnnotationViewIDUnknown')
        yield (t,z,'compoundName')
        yield (z,z+1,'rotationPresent')
        if r['rotation']:
            assert q-z==73
            yield (z+1,q,'rotation3x3')
        else:
            assert q-z==1
        yield (q,p,'frameVectorUnknown')
        yield (p,p+8,'unitScalar')
        yield (p+8,x,'frameTailUnknown')
        yield (x,x+4,'unicodeCStringHeader')
        yield (x+4,k,'lastTextPayloadUnknown')
        last=k


def main(source,dest):
    payload=json.loads(lzma.decompress(source.read_bytes()))
    wanted=defaultdict(list)
    for r in payload['rows']:
        steps=list(placements(r))
        assert steps[0][0]>=r['left'] and steps[-1][1]<=r['right']
        assert all(a<z and (j==0 or a==steps[j-1][1]) for j,(a,z,k) in enumerate(steps))
        wanted[r['file'][:8],r['stream'],None].extend((a,z,'displayViewList.'+k,1273,('outside',))
                                                    for a,z,k in steps)
    base={(h,i):p for h,i,p in read(186,'ledger') if (h,i,None) in wanted}
    early=[{(h,i,j):p for h,i,j,p in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1273]
    C=json.loads((BASE/'EXP1271'/'counts.json').read_text())
    C['remainingDisplayLists']=763357
    added,conflicts=Counter(),defaultdict(Counter)
    results=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            target=wanted.pop(key,None)
            if not target:
                continue
            assert kind=='DisplayLists'
            p=base.pop((h,i))
            for layer in early:
                if q:=layer.pop(key,None):
                    p=merge(p,q,size)
            delta=plan(p,sorted(target),conflicts)
            if delta:
                results.append([*key,delta])
            for a,z,k,_,prior in delta:
                assert prior=='outside'
                added[k]+=z-a
    assert not wanted and not base and not any(early)
    n=sum(added.values())
    m=sum(x for k,x in added.items() if labelled_unknown(k))
    proposed=payload['totals']['bodyBytes']
    assert n+sum(sum(a.values()) for a in conflicts.values())==proposed
    C.update(newExtractedBytes=n,proposedExtractedBytes=proposed,refinedExtractedBytes=0,
             explicitUnknownChange=m,byLabel=added,refinedByLabel={},affectedStreams=len(results),
             conflicts=conflicts,deltaSHA256=write(dest,sorted(results)))
    C['extractedExplicitUnknown']+=m
    C['remainingBytes']['extracted']-=n
    C['remainingDisplayLists']-=n
    print(json.dumps(C,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
