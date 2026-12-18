"""Locate the checked temporary-axis and display attachment fields."""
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
sp=spec_from_file_location('previous_atlas',B/'EXP998'/'coverage.py')
A=module_from_spec(sp)
sp.loader.exec_module(A)
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

output,root,maps,temp,fields,native=map(Path,sys.argv[1:])
T=json.loads(temp.read_text())['rows']
F=json.loads(lzma.decompress(fields.read_bytes()))['rows']
N=json.loads(lzma.decompress(native.read_bytes()))['rows']
by=defaultdict(list)
for r in T:
    by[r['file']].append((r,'temp'))
for r in F:
    by[r['file']].append((r,'display'))
circles={(r['file'],r['stream'],r['at']) for r in N if len(r['circles'])==1 and r['form']=='shared point'}
wanted=defaultdict(set)
for f in inputs(root,maps):
    for r,kind in by.pop(f['sha'],()):
        i=r['stream']
        b=f['streams'][i]['data']

        def mark(a,z,label):
            assert a<z<=len(b)
            allowed=['outside']
            if kind=='display':
                allowed.append('displayDimension.placementFieldsUnknown')
            elif label=='temporaryPlaneAxis.sourceLocalKey':
                allowed.append('directNameCopyFrame.precedingWordsUnknown')
            wanted[f['sha'][:8],i,None].add((a,z,label,1003,tuple(allowed)))

        if kind=='temp':
            for ref in r['refs']:
                p=ref['referenceAt']
                assert struct.unpack_from('<III',b,p)==(ref['source'],ref['stamp'],ref['axisLocalWord'])
                mark(p,p+4,'temporaryPlaneAxis.sourceFeatureId')
                mark(p+4,p+8,'temporaryPlaneAxis.sourceStamp')
                mark(p+8,p+12,'temporaryPlaneAxis.sourceLocalKey')
                a=ref['markersAt']
                assert b[a:a+8]==bytes.fromhex('c7cfffffc7cfffff')
                assert struct.unpack_from('<I',b,a+12)[0]==ref['release']
                mark(a,a+8,'temporaryPlaneAxis.minus12345')
                mark(a+12,a+16,'temporaryPlaneAxis.storedRelease')
                point,direction=ref['pointAt'],ref['directionAt']
                mark(point,point+24,'temporaryPlaneAxis.point')
                mark(direction,direction+24,'temporaryPlaneAxis.direction')
            continue
        a=r['endOfStrings']
        if r['minusOne']:
            assert struct.unpack_from('<d',b,a+48)[0]==-1
            mark(a+48,a+56,'dimensionTail.minusOneUnknown')
        if r['copied']:
            assert b[a+40:a+48]==b[a+298:a+306] and struct.unpack_from('<d',b,a+40)[0]>0
            mark(a+40,a+48,'dimensionTail.positiveScalar')
            mark(a+298,a+306,'dimensionTail.positiveScalarCopy')
        if r['secondUnit']:
            assert abs(math.hypot(*struct.unpack_from('<3d',b,a+194))-1)<=1e-12
            label='measurementAxis' if r['repeatedEndpoints'] and r['secondParallelError']<=1e-12 else 'secondUnitVectorUnknown'
            mark(a+194,a+218,'dimensionTail.'+label)
        if r['repeatedEndpoints']:
            mark(a+56,a+152,'dimensionTail.repeatedAttachmentPoints')
        if (f['sha'],i,a) in circles:
            assert not r['repeatedEndpoints']
            mark(a+56,a+80,'dimensionTail.checkedCircleCentre')
            mark(a+104,a+128,'dimensionTail.checkedCircleCentreCopy')
assert not by

prior=json.loads((B/'EXP998'/'counts.json').read_text())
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
print(json.dumps(dict(deltaSHA256=write(output,sorted(update)),byLabel=adds,conflicts=conflicts,
                      newExtractedBytes=n,refinedByLabel=refined,refinedExtractedBytes=sum(refined.values()),remainingBytes=remain,
                      extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                      **{k:prior[k] for k in other}),sort_keys=True,indent=2))
