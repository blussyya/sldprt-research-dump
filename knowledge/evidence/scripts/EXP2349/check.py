from collections import Counter
import json,lzma
from pathlib import Path
import sys

S=Path(sys.argv[1])
before={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']}
counts=Counter();byType=Counter();rows=[]
for r in json.load(sys.stdin):
    k=(r['h'],r['stream'],r['frame'])
    p=before.pop(k)
    assert not r.get('refusal') and all(r[z]==p[z] for z in ('h','config','code','expandedDigest','streamDigest','bytes'))
    counts.update(r['counts'])
    for x in r['found']:
        I,j,C,n,at,L,form,LAt,sz,code,types,own,rev,wrong,owner,edge,fin,eq,limitRows=x
        byType[(r['code'],form,own)]+=1
        rows.append([*k,*x])
assert not before and len(rows)==2*counts['typed chart extents']
print(json.dumps(dict(counts=counts,byType=[[*k,n] for k,n in sorted(byType.items())],
                      rows=sorted(rows,key=lambda q:(q[0],q[1],q[2],q[3],q[4]))),
                 sort_keys=True,separators=(',',':')))
