from pathlib import Path
import json,sys
from collections import Counter

p=Path(sys.argv[1])
d=json.load(sys.stdin)
assert d['candidates']==1000 and len(d['cases'])==11
old=json.loads((p/'EXP1907/proof.json').read_bytes())
known={r[0] for r in old['rows'] if r[1]==3800}
expanded=set()
news=[]
refusals=[]
for q in d['cases']:
    assert not q['oldGate']
    if q['newGate']:
        assert q['code']==3800 and q['pre']['selected']==q['new']['selected']==0
        assert q['new']['active']==q['new']['stamps']==q['new']['ids']==[0]
        assert not q['reason'] and q['new']['managerRosterAgrees'] and q['old']['why']=='only-native-config'
        assert q['primary']['parsed'] and q['primary']['worlds']==1
        assert not q['primary']['halfCylinderRoster']
        expanded.add(q['h']);news.append(q)
    else:
        assert q['code']==10000 and q['pre']==q['new']==q['old']
        assert q['new']['stamps']==[1,2,3] and q['new']['active']==q['new']['ids']==[3]
        assert not q['new']['matching'] and q['new']['managerRosterAgrees']
        refusals.append(q)
assert len(news)==10 and expanded==known and len(refusals)==1
assert sum(q['primary']['bodyCount'] for q in news)==9
assert sum(q['primary']['rootedBodyCount'] for q in news)==9
summary=dict(netCases=1000,previousScreenPassed=989,replayedWithExistingKnownShortRule=999,
    oldShortHeaderMetadata=len(known),completeHeadsAddedToScreen=len(news),
    rootedBodyHeadsAddedToScreen=9,bodylessAddedToScreen=1,additionalHalfCylinderRosters=0,
    exactNewSolidBodies=0)
print(json.dumps(dict(summary=summary,cases=sorted(news+refusals,key=lambda row:row['h'])),
    separators=(',',':'),sort_keys=True))
