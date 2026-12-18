"""Locate the checked sheet-template frames in the extracted atlas."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked,merge,plan,read,write
sp=spec_from_file_location('previous_atlas',B/'EXP1003'/'coverage.py')
A=module_from_spec(sp)
sp.loader.exec_module(A)
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

output,root,maps,frames=map(Path,sys.argv[1:])
W=defaultdict(list)
for r in json.loads(frames.read_text()):
    W[r['file']].append(r)
wanted=defaultdict(set)
for f in inputs(root,maps):
    for r in W.pop(f['sha'],()):
        i=r['stream']
        b=f['streams'][i]['data']
        a=r['at']
        assert a==r['nameEnd']+{7000:862,12000:920}[f['version']]
        assert a-1==r['flagAt'] and b[a-1]==1 and struct.unpack_from('<d',b,a+96)[0]==1
        for x,z,label in ((a-1,a,'explicitFrameFlag'),(a,a+72,'frameRotation'),
                          (a+72,a+96,'frameTranslationMetres'),(a+96,a+104,'frameUnitScale')):
            wanted[f['sha'][:8],i,None].add((x,z,'sheetBodyTemplate.'+label,1009,('outside',)))
assert not W

prior=json.loads((B/'EXP1003'/'counts.json').read_text())
ledger={(d,i):r for d,i,r in read(186,'ledger')}
deltas=[{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None}for n in A.ATLAS_DELTAS]
adds=Counter()
explicit=0
conflicts=defaultdict(Counter)
update=[]
for h,(_,_,_,_,streams) in read(186,'atlas').items():
    for i,(kind,size,_) in enumerate(streams):
        key=(h[:8],i,None)
        if not (M:=wanted.pop(key,())):
            continue
        assert kind=='Config-N-ResolvedFeatures'
        cur=ledger[h[:8],i]
        for d in deltas:
            if p:=d.get(key):
                cur=merge(cur,p,size)
        clip=plan(cur,M,conflicts)
        if clip:
            update.append([*key,clip])
        for start,end,k,_,before in clip:
            assert before=='outside'
            w=end-start
            adds[k]+=w
            explicit+=w*A.labelled_unknown(k)
assert not wanted
n=sum(adds.values())
remain=dict(prior['remainingBytes'])
remain['extracted']-=n
other=('remainingDownstreamIdData','remainingCAMStream','remainingCMgr','remainingDisplayLists',
       'remainingExpanded','remainingVisualStates','expandedExplicitUnknown')
print(json.dumps(dict(deltaSHA256=write(output,sorted(update)),byLabel=adds,conflicts=conflicts,
                      newExtractedBytes=n,remainingBytes=remain,
                      extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                      **{k:prior[k] for k in other}),sort_keys=True,indent=2))
