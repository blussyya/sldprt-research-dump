import json
import sys
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
spec=spec_from_file_location('previous_atlas',BASE/'EXP728'/'coverage.py')
atlas=module_from_spec(spec)
spec.loader.exec_module(atlas)

out, source=map(Path,sys.argv[1:3])
wanted=defaultdict(set)
for d,i,c,a,z,favorite,nonaxis,controls in json.loads(source.read_text())['rows']:
    assert z-a==24 and favorite-a in (282,310)
    assert controls[1:3]==[False,False] and controls[3:5]==[False,False]
    wanted[d,i,None].add((a,z,'parameterDisplayMid.unitVector',735,('outside',)))
prior=json.loads((BASE/'EXP728'/'counts.json').read_text())
ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
deltas=[{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in atlas.ATLAS_DELTAS]
conflicts=defaultdict(Counter);added=Counter();explicit=0;changes=[]
for digest,(_,_,_,_,streams) in read(186,'atlas').items():
    d=digest[:8]
    for i,(kind,size,_) in enumerate(streams):
        key=(d,i,None)
        if not (proposals:=wanted.pop(key,())):
            continue
        assert kind=='Config-N-ResolvedFeatures'
        rr=ledger[d,i]
        for layout in deltas:
            if x:=layout.get(key):
                rr=merge(rr,x,size)
        clip=plan(rr,proposals,conflicts)
        if clip:
            changes.append([d,i,None,clip])
        for a,z,label,_,previous in clip:
            assert previous=='outside'
            added[label]+=z-a
            explicit+=(z-a)*atlas.labelled_unknown(label)
assert not wanted
n=sum(added.values())
remaining=Counter(prior['remainingBytes']);remaining['extracted']-=n
fields={k:prior[k] for k in ('remainingDownstreamIdData','remainingCMgr','remainingVisualStates','remainingExpanded','remainingDisplayLists')}
print(json.dumps(dict(deltaSHA256=write(out,sorted(changes)),byLabel=added,conflicts=conflicts,newExtractedBytes=n,
 remainingBytes=remaining,extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
 expandedExplicitUnknown=prior['expandedExplicitUnknown'],
 remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,**fields),sort_keys=True,indent=2))
