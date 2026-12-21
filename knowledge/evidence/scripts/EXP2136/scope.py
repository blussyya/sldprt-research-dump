import json,lzma
from pathlib import Path
import sys

p=Path(sys.argv[1])
N=json.loads(lzma.decompress(b''.join(f.read_bytes() for f in sorted((p/'EXP1581').glob('proof.part*.xz')))))
W={r['h']:r for r in json.loads(lzma.open(p/'EXP1448/checked.json.xz').read())['rows']}
picks={}
for r in N:
    count=sum(t.get('role')=='cone' and t.get('reason')=='literal cone equation disagrees' for t in r.get('fail',[]))
    if not count:continue
    z=W[r['h']]
    assert z['code']==r['code'] and z['group']==r['group']
    picks[r['h']]={**z,'strictPriorConeNominationCount':count,'control':None}
assert len(picks)==170
for h,z in W.items():
    if h.startswith(('093c8411','e241ae11','6c0a13ca','4b79fa2f')):
        control='priorExactJoinControl' if h.startswith('4b79fa2f') else 'priorExactCone'
        if h in picks:picks[h]['control']=control
        else:picks[h]={**z,'strictPriorConeNominationCount':0,'control':control}
assert sum(z['control']=='priorExactCone' for z in picks.values())==3
assert sum(z['control']=='priorExactJoinControl' for z in picks.values())==1
print(json.dumps({'rows':list(picks.values())},sort_keys=True,separators=(',',':')))
