"""Add disjoint, source-verified whole solids to the frozen manifest."""
from collections import Counter
import json
import lzma
import sys

base, planar, membership = sys.argv[1:]
A=json.load(open(base))
P=json.load(lzma.open(planar))
M=json.load(lzma.open(membership))['rows']
table={(r['h'],r['sel']['selected']):r for r in M if r.get('native') and r['native'].get('faces')}
known={(r['file'],r['config']) for r in A['parts']}
assert len(known)==106
new=[]
already=0
for r in P:
    if r['status']!='exact embedded whole planar solid':
        continue
    key=r['h'],r['config']
    m=table[key]
    n=m['native']
    assert n['bodies']==1 and n['errors']==0 and n['faces']==r['faces']
    assert m['group']==r['group'] and m['code']==r['code']
    assert len(r['nativeLoopDigests'])==r['faces']
    assert r['checks']['facePairs']==r['faces']*(r['faces']-1)//2
    if key in known:
        already+=1
        continue
    new.append(dict(file=r['h'],config=r['config'],version=r['code'],cohort=r['group'],
        family='embedded planar boundary',faces=r['faces'],controls=dict(
            eulerCharacteristic=r['eulerCharacteristic'],facePairs=r['checks']['facePairs'])))
assert already==26 and len(new)==3
rows=sorted(A['parts']+new,key=lambda r:(r['family'],r['version'],r['file']))
assert len({r['file']for r in rows})==109
counts=Counter((r['family'],r['cohort'])for r in rows)
print(json.dumps(dict(parts=rows,counts=[[*k,n]for k,n in sorted(counts.items())],
    original=sum(r['cohort']=='original'for r in rows),net=sum(r['cohort']=='net'for r in rows),
    versions=sorted({r['version']for r in rows})),sort_keys=True,separators=(',',':')))
