"""Add the independently bounded CMgr compact atom lists to the atlas."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1106'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def main(delta,evidence):
    rows=json.loads(lzma.decompress(evidence.read_bytes()))['rows']
    patches=defaultdict(set)
    for r in rows:
        if 'start' not in r:
            continue
        a=r['start']
        n=len(r['rows'])
        e=len(r['links'])
        addresses=[(a,'keyCount'),(a+4+8*n,'betweenListsUnknown'),(r['edgeCountAt'],'linkCount')]
        for w in range(n):
            p=a+4+8*w
            addresses.extend([(p,'atomKey'),(p+4,'secondKeyWordUnknown')])
        for w in range(e):
            p=r['edgeCountAt']+4+8*w
            addresses.extend([(p,'childKey'),(p+4,'parentKey')])
        for p,label in addresses:
            assert a<=p<p+4<=r['end']
            patches[r['file'][:8],r['stream'],None].add((p,p+4,'cmgrCompactAtoms.'+label,1111,('outside',)))
    previous=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if j is None} for n in A.ATLAS_DELTAS]
    ledger={(d,i):v for d,i,v in read(186,'ledger')}
    conflicts=defaultdict(Counter)
    added=Counter()
    layer=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,size,_) in enumerate(streams):
            key=h[:8],i,None
            if not (request:=patches.pop(key,None)):
                continue
            assert kind=='CMgr'
            bounds=ledger[key[:2]]
            for p in previous:
                if chunk:=p.get(key):
                    bounds=merge(bounds,chunk,size)
            selected=plan(bounds,request,conflicts)
            if selected:
                layer.append([*key,selected])
                for a,z,label,_,old in selected:
                    assert old=='outside'
                    added[label]+=z-a
    assert not patches
    counts=json.loads((BASE/'EXP1106'/'counts.json').read_text())
    size=sum(added.values())
    counts.update(newExtractedBytes=size,refinedExtractedBytes=0,byLabel=added,refinedByLabel={},
                  conflicts=conflicts,deltaSHA256=write(delta,sorted(layer)))
    counts['remainingBytes']['extracted']-=size
    counts['remainingCMgr']-=size
    counts['extractedExplicitUnknown']+=sum(n for label,n in added.items()if A.labelled_unknown(label))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
