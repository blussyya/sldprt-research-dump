"""Locate checked extrusion states and both independently verified length fields."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked,merge,plan,read,write
sp=spec_from_file_location('previous_atlas',B/'EXP1011'/'coverage.py')
A=module_from_spec(sp)
sp.loader.exec_module(A)
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

output,root,maps,display,legacy,state=map(Path,sys.argv[1:])
W=defaultdict(list)
parse=lambda path: json.loads(lzma.decompress(path.read_bytes()))
for r in parse(display)['rows']:
    if r['firstValue']==0 and r['laterErrorMetres']<=1e-9:
        W[r['file'],r['stream']].append((r,'projection'))
for r in parse(legacy)['rows']:
    if r['code']<10000 and r['error']<=1e-9:
        W[r['file'],r['stream']].append((r,'parameter'))
for scope in parse(state):
    assert scope['code']==9000
    for r in scope['rows']:
        assert r['flag'] in (0,1) and r['flag']==int(not r['heads'])
        W[scope['file'],scope['stream']].append((r,'state'))

wanted=defaultdict(set)
for f in inputs(root,maps):
    for s in f['streams']:
        i,b=s['id'],s['data']
        for r,kind in W.pop((f['sha'],i),()):
            allowed=('outside',)
            if kind=='projection':
                a=r['at']+274
                assert struct.unpack_from('<d',b,a)[0]==r['laterValue']
                assert abs(r['laterValue']-r['projectedMetres'])<=1e-9
                width=8
                label='dimensionTail.projectedLengthMetres'
                allowed+=('displayDimension.placementFieldsUnknown',)
            elif kind=='parameter':
                a=r['typedAt']
                assert struct.unpack_from('<d',b,a)[0]==r['value'] and b[a-6:a]==bytes(6)
                width=8
                label='featureParameter.checkedLegacyLengthMetres'
            else:
                a=r['end']+18
                assert struct.unpack_from('<I',b,a)[0]==r['flag']
                width=4
                label='extrusion.suppressionWord'
                allowed+=('featureNode.fixedPrefixUnknown',)
            wanted[f['sha'][:8],i,None].add((a,a+width,label,1016,allowed))
assert not W

prior=json.loads((B/'EXP1011'/'counts.json').read_text())
ledger={(d,i):r for d,i,r in read(186,'ledger')}
deltas=[{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None}for n in A.ATLAS_DELTAS]
adds=Counter()
refined=Counter()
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
            w=end-start
            if before=='outside':
                adds[k]+=w
            else:
                refined[k]+=w
            explicit+=w*(A.labelled_unknown(k)-A.labelled_unknown(before))
assert not wanted
n=sum(adds.values())
remain=dict(prior['remainingBytes'])
remain['extracted']-=n
other=('remainingDownstreamIdData','remainingCAMStream','remainingCMgr','remainingDisplayLists',
       'remainingExpanded','remainingVisualStates','expandedExplicitUnknown')
print(json.dumps(dict(deltaSHA256=write(output,sorted(update)),byLabel=adds,refinedByLabel=refined,
                      conflicts=conflicts,newExtractedBytes=n,remainingBytes=remain,
                      extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                      **{k:prior[k] for k in other}),sort_keys=True,indent=2))
