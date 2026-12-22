from pathlib import Path
import json,sys

S=Path(sys.argv[1])
old=json.loads((S/'EXP1894/final.json').read_bytes())
A=json.load(sys.stdin)
assert len(A)==1
q=A[0]
prior=next(r for r in old if r['h']==q['h'])
assert q['selection']==prior['selection'] and q['selection']['selected'] is None and q['primary'] is None
assert q['scope']==[x for x in prior['scope'] if x[0]=='Config-0-Body']
assert len(q['frames'])==len(prior['frames'])==1
f=q['frames'][0]
sharing=f.pop('sharing')
assert f==prior['frames'][0]
assert f['source']=='Config-0-Body' and f['encoding']=='implode'
out=dict(h=q['h'],code=q['code'],frame=f,selection=q['selection'],sharing=sharing)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
