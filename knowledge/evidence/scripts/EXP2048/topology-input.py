import json,lzma,sys
from pathlib import Path
S=Path(sys.argv[1])
names={'bf11f45c','d889c6fc','4df87793'}
scope=json.load(open(sys.argv[2]))['rows']
ledger=json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']
rows=[]
for r in scope:
    h=r['h']
    if h[:8] not in names:continue
    assert len(r['local'])==1 and len(r['local'][0]['scope']['bodies'])==1
    a=r['local'][0]; b=a['scope']['bodies'][0]
    l,=[l for l in ledger if l['h']==h and l['expandedDigest']==a['digest'] and l['streamDigest']==r['localDigest'] and l['offsets'][0]==a['at']]
    assert b['id']>=1 and b['member']==1
    q=[None]*14
    for k,v in {0:h,1:l['stream'],2:l['frame'],3:a['digest'],4:r['code'],5:r['cfg'],12:a['scope']['faceCount'],13:b['id']}.items():q[k]=v
    rows.append(q)
assert len(rows)==3
print(json.dumps(dict(rows=rows),sort_keys=True,separators=(',',':')))
