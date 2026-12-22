import json
import sys
from collections import Counter
from pathlib import Path

prior={r['h']:r for r in json.loads(Path(sys.argv[1]).read_bytes())}
out=[]
for r in json.load(sys.stdin):
    t,=r['frames']
    p,=prior[r['h']]['frames']
    g=t['localGeometry']
    assert g['completeShells']
    assert r['selection']==prior[r['h']]['selection']
    for k in ('expandedDigest','schema','encoding','bytes','used','unresolved'):
        assert t[k]==p[k]
    assert g['failures']==p['localGeometry']['failures']
    by={}
    for a in g['precisionRows']:
        field=a['field']
        by.setdefault(field,Counter())[a['state']]+=1
    assert sum(map(sum,(x.values() for x in by.values())))==t['faceCount']+t['edgeCount']+t['vertexCount']
    rows=g['precisionUses']
    assert len(rows)==len(g['failures'])
    key=lambda r:tuple(r[k] for k in ('face','edge','fin','point','kind'))
    assert list(map(key,rows))==list(map(key,g['failures']))
    out.append(dict(h=r['h'],code=r['code'],frame=t['expandedDigest'],bytes=t['bytes'],
        schema=t['schema'],littleEndian=g['littleEndian'],selection=r['selection'],
        unresolved=t['unresolved'],precisionRoster=by,precisionRows=g['precisionRows'],
        bodyLinear=g['bodyLinear'],bodySize=g['bodySize'],missComparisons=rows))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
