"""Separate scoped name witnesses from state changes and sibling candidates."""
from collections import Counter
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);R=[]
for i,path in enumerate(('original-proof.json','net-proof-1.json','net-proof-2.json')):
    a=json.loads((p/f'candidate-{i}.json').read_text())
    z=json.loads((p/path).read_text());assert a['h']==z['h'] and a['cfg']==z['cfg']
    st=[];ct=Counter()
    for cfg,sh,k,rows in z['rows']:
        ct['testedSameConfiguration']+=cfg==a['cfg']
        same=[x for x in rows if x[2]]
        hit=[[x[0],x[1],x[5]]for x in same if x[3]]
        shifts=sum(any(x[4]) for x in same)
        ct['shiftedWordMatches']+=shifts
        ct['sameConfigOwnerStampObservations']+=len(same) if cfg==a['cfg'] else 0
        ct['sameConfigExactNameWordObservations']+=len(hit) if cfg==a['cfg'] else 0
        ct['siblingExactNameWordObservations']+=len(hit) if cfg!=a['cfg'] else 0
        st.append([cfg,sh,k,len(same),hit])
    assert ct['shiftedWordMatches']==0
    R.append(dict(ref={k:v for k,v in a.items()if k!='shifted'},tests=ct,states=st))
assert [x['tests']['sameConfigExactNameWordObservations']for x in R]==[8,1,0]
assert R[2]['tests']['sameConfigOwnerStampObservations']==104
print(json.dumps(R,sort_keys=True,separators=(',',':')))
