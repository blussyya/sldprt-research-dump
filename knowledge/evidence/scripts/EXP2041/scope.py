from pathlib import Path
import json,lzma,sys
s=Path(sys.argv[1])
def load(e):
    parts=sorted((s/f'EXP{e}').glob('proof.part??.xz'))
    return json.loads(lzma.decompress(b''.join(p.read_bytes() for p in parts)))
m=json.load(lzma.open(s/'EXP1448/checked.json.xz','rt'))['rows']
roster={r['h']:r for r in m}
i=json.loads((s/'EXP2026/inventory.json').read_bytes())
known={r['fileSHA256']for k in ('solids','sheets','additionalSourceCases')for r in i[k]}
a=load(1581); good=[r for r in a if not r['fail']]
unseen=[r for r in good if r['h']not in known]
assert len(a)==942 and len(good)==49 and len(unseen)==2
assert sorted(r['h'][:8]for r in unseen)==['81528ee1','8f10bdce']
assert all(r['meridian']['status']=='ring not exactly placed' for r in unseen)
# The aggregate mask omits caps whose circles have no POINT records.
cf=json.load(lzma.open(s/'EXP1944/scopes.json.xz','rt'))
cp=json.load(lzma.open(s/'EXP1945/merged.json.xz','rt'))['perSource']
cl={q['h']:q['endpoints'] for q in load(1589)}
cy={r[0]:r[4:] for r in json.loads((s/'EXP1950/final.json').read_bytes())['files']}
p={r['h']:r['count'] for r in cp}
c={r['h']:r['counts'] for r in cf}
rows=[]
for r in unseen:
    h=r['h']
    assert cl[h]['exact']==cl[h]['off']==c[h]['checkedEdges']==p[h].get('point owner reciprocal',0)==0
    assert h not in cy
    rows.append({'membership':roster[h],'preflight':r})
print(json.dumps({'preflightSourceCount':len(a),'completePreflightCount':len(good),'rows':rows}))
