"""Add checked CMgr body components and leave unassigned words explicit."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1062'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(components,native):
    data=json.loads(components.read_bytes())
    witnesses={(r['file'],g['config'],row['at']):row
               for r in json.loads(lzma.decompress(native.read_bytes()))
               for g in r['groups'] for row in g['rows']}
    spans=defaultdict(set)
    for r in data:
        key=r['file'][:8],r['stream'],None
        def add(a,z,kind):
            assert a<z<=r['creationBoundary']
            spans[key].add((a,z,'managerBodyComponent.'+kind,1066,('outside',)))
        firstBody=r['start']
        classEnd=firstBody+6+len(r['literalBodyClass'])
        add(firstBody,classEnd,'literalBodyClass')
        for g in r['groups']:
            if not g['declaredShortfall']:
                add(g['countAt'],g['countAt']+4,'bodyListCount')
            for row in g['entries']:
                p=row['componentAt']
                end=row['componentEnd']
                w=witnesses.pop((r['file'],g['config'],p))
                assert row['firstAtom']==w['first'] and row['secondAtom']==w['second']
                assert end-p in (79,83)
                if row['shortBody'] is not None:
                    add(p-4,p-2,'repeatedBodyClass')
                if row['shortComponent'] is not None:
                    add(p-2,p,'repeatedComponentClass')
                else:
                    assert classEnd+23==p
                    add(classEnd,p,'literalComponentClass')
                add(p,p+3,'prefixUnknown')
                add(p+3,p+4,'componentMode')
                add(p+4,p+7,'modeRemainderUnknown')
                add(p+7,p+11,'currentFirstAtom'if w['headFirst']else 'firstKeyUnknown')
                add(p+11,p+15,'currentSecondAtom'if w['headSecond']else
                    'earlierSecondAtom'if w['earlierSecondSamePointer']else 'secondKeyUnknown')
                add(p+15,p+43,'middleBytesUnknown')
                add(p+43,p+59,'allOnesUnknown')
                add(p+59,end,'footerBytesUnknown')
    assert not witnesses
    return spans


def main(delta,components,native):
    wanted=requests(components,native)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    prev=[{(d,i,j):r for d,i,j,r in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    counts=json.loads((B/'EXP1062'/'counts.json').read_text())
    conflicts=defaultdict(Counter)
    adds=Counter()
    patch=[]
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,size,_)in enumerate(streams):
            key=h[:8],i,None
            if not(w:=wanted.pop(key,None)):
                continue
            assert kind=='CMgr'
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
    counts['remainingCMgr']-=n
    counts['extractedExplicitUnknown']+=sum(n for label,n in adds.items()if A.labelled_unknown(label))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
