"""Compare typed saved-state replays without retaining differing header words."""
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
old={r['h']:r for r in json.load(p.open())}
out=[]
for q in json.load(sys.stdin):
    h=q['h']; prev=old.pop(h)
    a,b=q['subjects']
    assert [a['id'],b['id']]==prev['checkedIds']
    assert not a['error'] and not b['error'] and a['mismatch']==b['mismatch']=={}
    assert a['visited']==b['visited'] and a['steps']==b['steps']
    assert [a['covered'],b['covered']]==[v['frames'][1][3] for v in prev['sources']]
    assert [x[4:6] for x in a['changes']]==prev['deltaDifferenceRanges']
    assert [x[:6] for x in a['changes']]==[y[:6] for y in b['changes']]
    assert all(x[1]==3 and x[3]-x[2]==4 for x in a['changes'])
    spans=[x[:6] for x in a['changes']]
    shifts=[y[6]-x[6] for x,y in zip(a['changes'],b['changes'])]
    assert set(j[0] for j in spans)=={s[0] for s in a['steps']}
    out.append(dict(file=h,ids=prev['checkedIds'],visited=a['visited'],changedWordSpans=spans,
                    pairwiseWordDisplacements=shifts,typedReplayStates=a['steps']))
assert not old and [len(x['typedReplayStates']) for x in out]==[4,3]
assert [x['pairwiseWordDisplacements'] for x in out]==[[-76,120,120,120],[1,135,135]]
print(json.dumps(out,sort_keys=True,separators=(',',':')))
