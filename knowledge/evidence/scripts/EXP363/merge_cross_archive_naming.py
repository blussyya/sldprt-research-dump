"""EXP-363. Locate checked cross-archive naming prefixes and feature links."""
import itertools
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339,338)]
from extend import checked,merge,plan,read,write
from merge_tail_and_chain import disjoint
from version_coverage import DELTAS

ALLOWED=('outside','sketch.object','recovered.externalUnknown',
         'configurationSketch.objectUnknown','olderSketch.segmentPrefixAndObjectUnknown')


def annotations():
    want=defaultdict(list)
    for d,i,code,family,steps,ids,attested in checked(362):
        assert len(steps)==len(ids)
        spans=set()
        for a in itertools.accumulate(steps):
            spans.update(((a,a+2,'featureClassTag'),(a+2,a+4,'documentSlot'),
                          (a+4,a+8,'featureID'),(a+8,a+12,'storedSecond')))
        for h,q in attested:
            assert h+38<=q and (q+4,q+6,'featureClassTag') in spans
            spans.update(((h,h+8,'topologyFirstWords'),(h+8,h+12,'topologyKind'),
                          (h+12,h+20,'topologyPrefixFieldsUnknown'),
                          (h+20,h+36,'topologyF64Sentinels'),(h+36,h+38,'topologyZeroWord'),
                          (q,q+2,'namingRowTag'),(q+2,q+4,'namingRowContext')))
        want[d[:8],i].extend((a,z,'crossArchiveNaming.'+name,362,ALLOWED) for a,z,name in sorted(spans))
    return want


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None}
             for n in (*DELTAS,345,348,351,354,356,360)]
    want=annotations()
    prev=json.loads((BASE/'EXP360/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
    refined=Counter()
    left=Counter()
    conflicts=defaultdict(Counter)
    incoming=Counter()
    for sha,(_,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for old in deltas:
                prior=merge(prior,old.pop(key,[]),n)
            candidates=disjoint(want.pop(key,[]),incoming)
            patch=plan(prior,candidates,conflicts)
            if patch:
                edits.append([*key,None,patch])
            for a,z,_,_,old in patch:
                counter=new if old=='outside' else refined
                counter[kind]+=z-a
            for a,z,k,*_ in merge(prior,patch,n):
                if k=='outside':
                    left[kind]+=z-a
    assert not ledger and not want and not any(deltas)
    assert prev['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newByFamily=new,refinedByFamily=refined,
                          overlap=conflicts,incomingOverlap=incoming,remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=prev['expanded'])),
                      indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
