"""Refine only the body fields checked by a unique main-chain face transition."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent
PREFIX='featureReferencePrelude.'


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def request(lists, transitions):
    rows={(r['file'][:8],r['stream'],r['at']):r for r in load(lists)['rows']}
    want=defaultdict(set)
    for q in load(transitions)['rows']:
        h,i,a=(q[k] for k in ('file','stream','at'))
        r=rows.pop((h,i,a))
        p=r['body']
        assert r['bodyWords']==[*q['atoms'],q['third']] and r['owner']==q['feature']
        if len(q['transitions'])!=1:
            continue
        stage=q['transitions'][0]
        fields=[]
        if stage[4]==q['atoms'][0]:
            fields.append((4,'currentFeatureResultAtomId','bodyFirstWordUnknown'))
        if q['same']:
            assert stage[4:6]==q['atoms']
            fields.append((29,'priorBodyAtomId','bodySecondWordUnknown'))
            if q['third']==q['atoms'][1]:
                fields.append((33,'duplicatePriorBodyAtomId','bodyThirdWordUnknown'))
        for at,name,prior in fields:
            want[h,i,None].add((p+at,p+at+4,PREFIX+name,1233,(PREFIX+prior,)))
    assert not rows
    return want


def main(lists, transitions, out):
    want=request(lists,transitions)
    base={(h,i): r for h,i,r in read(186,'ledger') if (h,i,None) in want}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in want}
           for n in ATLAS_DELTAS if n!=1233]
    counts=json.loads((BASE/'EXP1232'/'counts.json').read_text())
    refined,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=want.pop(key,None)
            if not q:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            current=base.pop((h,i))
            for stage in prior:
                if d:=stage.pop(key,None):
                    current=merge(current,d,size)
            patch=plan(current,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert labelled_unknown(old) and not labelled_unknown(new)
                refined[new]+=z-a
    assert not want and not base and not any(prior)
    total=sum(refined.values())
    counts.update(newExtractedBytes=0,refinedExtractedBytes=total,explicitUnknownChange=-total,
                  byLabel={},refinedByLabel=refined,affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(out,sorted(changes)))
    counts['extractedExplicitUnknown']-=total
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
