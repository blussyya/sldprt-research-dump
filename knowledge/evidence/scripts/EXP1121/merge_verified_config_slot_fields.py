"""Refine the analytically verified fields inside the older slot bounds."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1118'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write

FIELDS=('densityFactor','centroidX','centroidY','centroidZ','volume','area','scaledMass',
        'scaledInertiaXX','scaledInertiaYY','scaledInertiaZZ','scaledInertiaXY','scaledInertiaXZ','scaledInertiaYZ')
ALLOW=('outside','threadSettings.firstDoublesUnknown','threadSettings.betweenDoublesAndStringUnknown',
       'massRecord.copiedFieldsUnknown')


def main(delta,source):
    data=json.loads(lzma.decompress(source.read_bytes()))
    locations={(r['file'],r['config'],r['at']):r for r in data['config-slots']['rows']}
    patch=defaultdict(set)
    for r in data['nativeFactorChecks']:
        if r['massRelative']>1e-9 or any(v['relative'] is not None and v['relative']>1e-8 for v in r['rawTensor']):
            continue
        if r['centroidResidual']>1e-9 or max(r['volumeRelative'],r['areaRelative'])>1e-9:
            continue
        k=r['file'],r['config'],r['at']
        a=r['at']
        loc=locations[k]
        assert r['densityAt']==a-8 and loc['relativeToDoubles']==8 and r['density']>0
        assert not any(r['shiftedDensityControl'])
        key=r['file'][:8],loc['stream'],None
        for j,label in enumerate(FIELDS):
            p=a-8+8*j
            patch[key].add((p,p+8,'configMassSlot.'+label,1121,ALLOW))
    previous=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    ledger={(d,i):v for d,i,v in read(186,'ledger')}
    conflicts=defaultdict(Counter)
    added=Counter()
    refined=Counter()
    output=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,size,_) in enumerate(streams):
            key=h[:8],i,None
            if not (request:=patch.pop(key,None)):
                continue
            assert kind=='Config-N'
            bounds=ledger[key[:2]]
            for prior in previous:
                if part:=prior.get(key):
                    bounds=merge(bounds,part,size)
            selected=plan(bounds,request,conflicts)
            if selected:
                output.append([*key,selected])
                for a,b,label,_,old in selected:
                    if old=='outside':
                        added[label]+=b-a
                    else:
                        assert A.labelled_unknown(old)
                        refined[label]+=b-a
    assert not patch
    counts=json.loads((BASE/'EXP1118'/'counts.json').read_text())
    size=sum(added.values())
    refined_size=sum(refined.values())
    counts.update(newExtractedBytes=size,refinedExtractedBytes=refined_size,byLabel=added,
                  refinedByLabel=refined,conflicts=conflicts,deltaSHA256=write(delta,sorted(output)))
    counts['remainingBytes']['extracted']-=size
    counts['remainingConfigN']-=size
    counts['extractedExplicitUnknown']-=refined_size
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
