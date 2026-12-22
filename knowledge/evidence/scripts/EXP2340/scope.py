"""Choose the fixed independently marked multi-configuration scope."""
import json
import lzma
from pathlib import Path
import sys

S=Path(sys.argv[1])
base={r['h']:r for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']}
rr=[]
for group in ('original','net'):
    for f in json.load(lzma.open(S/'EXP1619'/f'{group}.json.xz'))['rows']:
        if f['status']!='agrees' or len(f['ids'])<2 or f['flag']!=f['matching'] or f['flag']!=[f['selected']]:
            continue
        r=base[f['h']]
        assert r['sel']['active']==r['sel']['matching']==[f['selected']] and r['group']==group
        assert r['sel']['ids']==f['ids'] and r['sel']['selected']==f['xml']==f['selected']
        rr.append(r)
assert sum(r['group']=='original' for r in rr)==sum(r['group']=='net' for r in rr)==3
print(json.dumps(dict(rows=sorted(rr,key=lambda r:r['h'])),separators=(',',':')))
