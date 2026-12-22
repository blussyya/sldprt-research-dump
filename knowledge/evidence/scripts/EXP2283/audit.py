from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1]); d=Path(sys.argv[2])
rd=lambda p:json.loads((S/p).read_bytes())
prior=rd('EXP2264/ledger.json')
orig=prior['offsetNamespaces']; assert prior['through']==2264
assert orig['extracted']==6621267 and orig['resolvedFeatures']==3691146
proposal=json.loads((d/'proposal.json').read_bytes())
assert len(proposal)==56
current=rd('EXP2181/delta-and-ledger.json')
old=defaultdict(list)
for h,i,j,slots in current['delta']:
    if j is None:old[h,i].extend((a,b) for a,b,*_ in slots)
for k in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in rd(f'EXP{k}/proposal.json'):
        old[h,i].append((a,b))
add=defaultdict(list)
for h,i,a,b,field,scope,lo,hi,l,r,stamp in proposal:
    assert len(h)==64 and len(stamp)==64 and scope=='outside'
    assert lo<a<b<hi and b-a==4 and (l,r)==('copiedNamingLink.savedSecond','longParameterBlock.firstMarkerUnknown')
    assert field=='modernParameterLead.savedHistoryReleaseLE32'
    assert not any(a<y and x<b for x,y in old[h,i])
    assert not any(a<y and x<b for x,y,*_ in add[h,i])
    add[h,i].append([a,b,field,2280,'plain'])
D0=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(add.items())]
n=sum(y-x for h,i,j,rows in D0 for x,y,*_ in rows)
assert n==224
b0=rd('EXP2278/ledger.json')
b1=json.loads((Path(sys.argv[3])/'ledger.json').read_bytes()) if len(sys.argv)==4 else rd('EXP2282/ledger.json')
codes=(2278,2282)
spanLedger=defaultdict(list)
for k,d0 in zip(codes,(b0,b1),strict=True):
    for h,i,j,sp in d0['delta']:
        assert j is not None
        assert all(a<b and p==k for a,b,s,p,t in sp)
        if k==2282:
            assert not any(a<y and x<b for a,b,*_ in sp for x,y,*_ in spanLedger[h,i,j])
        spanLedger[h,i,j].extend(sp)
baseWin=spanLedger.copy()
total=sum(y-x for key,slots in baseWin.items() for x,y,*_ in slots)
assert total==192 and b0['optionalBytesAdded']==160 and b1['optionalBytesAdded']==32
result={**orig,'extracted':orig['extracted']-n,'resolvedFeatures':orig['resolvedFeatures']-n,
        'optionalIntersectionData':orig['optionalIntersectionData']-total,
        'optionalLocalBodies':orig['optionalLocalBodies']-total}
for k,x in b1['offsetNamespaces'].items():
    assert x==result[k]+(n if k in ('extracted','resolvedFeatures') else 0)
print(json.dumps({'through':2283,'offsetNamespaces':result,
   'bytesAdded':[[2280,'extractedResolvedFeatures',n],[2278,'optionalIntersectionData',160],[2282,'optionalIntersectionData',32]],
   'extractedDelta':D0,
   'optionalExpandedDeltaDigest':sha256(json.dumps([[h,i,j,sorted(v)] for (h,i,j),v in sorted(baseWin.items())],separators=(',',':')).encode()).hexdigest(),
   'rankSHA256':prior['rankSHA256']},sort_keys=True,separators=(',',':')))
