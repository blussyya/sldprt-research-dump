"""Locate the checked attachment and projection fields of display gaps."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked,merge,plan,read,write
sp=spec_from_file_location('previous_atlas',B/'EXP1009'/'coverage.py')
A=module_from_spec(sp)
sp.loader.exec_module(A)
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

output,root,maps,fields=map(Path,sys.argv[1:])
W=defaultdict(list)
for r in json.loads(lzma.decompress(fields.read_bytes()))['rows']:
    W[r['file']].append(r)
wanted=defaultdict(set)
for f in inputs(root,maps):
    for r in W.pop(f['sha'],()):
        i=r['stream']
        b=f['streams'][i]['data']
        q=r['at']
        assert r['code']==f['version'] and r['width'] in (282,310)

        def mark(x,z,label):
            wanted[f['sha'][:8],i,None].add((q+x,q+z,'dimensionGap.'+label,1011,('outside',)))

        def scalar(a):
            return struct.unpack_from('<d',b,q+a)[0]

        if r['minusOne']:
            assert scalar(48)==-1
            mark(48,56,'minusOneUnknown')
        if r['fourZeroPoints']:
            assert all(v==0 for v in struct.unpack_from('<12d',b,q+56))
            mark(56,152,'zeroPointTriplesUnknown')
        if r['width']==282:
            continue
        if 'chordMetres' in r:
            assert not r['fourZeroPoints']
            assert b[q+56:q+80]==b[q+80:q+104] and b[q+104:q+128]==b[q+128:q+152]
            mark(56,152,'repeatedAttachmentPoints')
        if r['secondUnit']:
            assert abs(math.hypot(*struct.unpack_from('<3d',b,q+194))-1)<=1e-12
            mark(194,218,'projectionDirection'if r.get('projectedMatch')else 'secondDirectionUnknown')
        if r['secondExactlyZero']:
            assert all(x==0 for x in struct.unpack_from('<3d',b,q+194))
            mark(194,218,'zeroDirectionUnknown')
        if r['copiedFirstValue']:
            assert scalar(40)>0 and b[q+40:q+48]==b[q+298:q+306]
            mark(40,48,'positiveScalar')
            mark(298,306,'positiveScalarCopy')
        if r.get('projectedMatch'):
            assert abs(scalar(274)-r['projectedMetres'])<=1e-9
            mark(274,282,'projectedLengthMetres')
            if r['lastEqualsProjection']:
                assert abs(scalar(298)-r['projectedMetres'])<=1e-9 and not r['copiedFirstValue']
                mark(298,306,'projectedLengthFooter')
assert not W

prior=json.loads((B/'EXP1009'/'counts.json').read_text())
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
