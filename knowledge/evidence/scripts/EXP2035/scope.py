import json,lzma,sys
from pathlib import Path
s=Path(sys.argv[1]); h='f8c2df353f91f19b6201478c889ef921357b579294fdc0aecc1377d154751d80'
i=json.loads((s/'EXP2026/inventory.json').read_bytes())
assert all(r['fileSHA256']!=h for k in ('solids','sheets','additionalSourceCases') for r in i[k])
def q(e,n):return json.load(lzma.open(s/f'EXP{e}'/n))
m=next(r for r in q(1448,'checked.json.xz')['rows'] if r['h']==h)
a=next(r for r in q(1699,'proof.json.xz')['frames'] if r['h']==h)
b=next(r for r in q(1701,'proof.json.xz')['frames'] if r['h']==h)
j=next(r for r in q(1587,'proof.json.xz') if r['h']==h)
assert j['status']=='exact planar line-loop refused' and j['config']==m['sel']['selected']==a['config']==b['config']==0
assert a['expandedDigest']==b['expandedDigest'] and a['streamDigest']==b['streamDigest']
assert len(a['rows'])==60 and len(b['rows'])==3
print(json.dumps({'membership':m,'prior':a,'nonunit':b}))
