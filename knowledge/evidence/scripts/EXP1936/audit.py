"""Check exact earlier-state rosters without repairing any dangling link."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1])
frames=json.load(sys.stdin)
old=json.loads(lzma.decompress((s/'EXP1853/detail-proof.xz').read_bytes()))
ass=old['frames']
assert len(frames)==len(ass)==289
ledger={}
total=Counter()
modes=Counter()
headControl={} 
labelChecks=0
for a,b in zip(frames,ass,strict=True):
    for k in ('h','code','config','stream','frame','streamDigest','expandedDigest','bytes'):
        assert a[k]==b[k]
    for k in ('null','localTyped','unresolved'):
        assert a['counts'].get(k,0)==b['counts'].get(k,0)
    total.update(a['counts'])
    modes[a['mode']]+=1
    assert not a['accepted'] and not a['negatives']
    key=a['h'],a['config']
    r=(a['code'],a['mode'],a['digest'],a['first'],a['stages'])
    if key in ledger:assert ledger[key]==r
    else:ledger[key]=r
    for n,x,y,target,kind,match,role,control in b['rows']:
        if role:
            assert not any(control)
            labelChecks+=1
assert len(ledger)==41 and labelChecks==1
case=Counter()
earlier=Counter()
head=Counter()
sample=[]
for (h,c),(code,mode,q,first,stages) in sorted(ledger.items()):
    case[mode]+=1
    if first is not None:head[('complete' if first[0] else 'partial')+' first roster, '+('nonempty' if first[1] else 'empty')]+=1
    for i,state,n,root,count in stages:
        earlier[state+' '+('nonempty' if n else 'empty')]+=1
        if n: sample.append([h,c,code,i,state,n,root,count])
assert case=={'checkedDeltaReplay':40,'noUniqueSameConfigPartition':1}
assert head=={'complete first roster, empty':34,'complete first roster, nonempty':6}
assert len(sample)==43 and all(q[-2:]==[0,0] for q in sample)
assert earlier=={'complete empty':309,'notCompleteWorldList nonempty':43}
assert total=={'unresolved':2958,'localTyped':353,'null':272}
print(json.dumps(dict(frameModes=modes,configModes=case,firstRosterControl=head,earlierRosters=earlier,
    counts=total,priorPositiveLinksPreserved=labelChecks,partialRosters=sample,
    replayScopeSHA256=sha256(json.dumps(sorted((h,c,*r) for (h,c),r in ledger.items()),separators=(',',':')).encode()).hexdigest()),
    separators=(',',':'),sort_keys=True))
