from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import unpack
import json
import lzma
import sys

s=Path(sys.argv[1])
r=json.load(sys.stdin)
old={a['h']:a for a in json.load(lzma.open(s/'EXP2412/proof.json.xz'))}
assert len(r)==26 and len({a['h'] for a in r})==26
results={}
def f(w):
    assert w[1]-w[0]==8
    return unpack('>d',bytes.fromhex(w[2]))[0]

for g in ('original','net'):
    scopes=[a for a in r if a['group']==g]
    stats=Counter()
    es=[]
    vs=[]
    ex=[]
    for a in scopes:
        q=old.pop(a['h'])
        assert all(a[k]==q[k] for k in ('code','group','cfg','stream','expandedDigest'))
        stats.update(a['counts'])
        for edge,t,pair in a['evidence']:
            es.append(f(t))
            assert all(p[3]==0 and p[6][-1]==p[7][-1]=='c2bc928f996e0000' for p in pair)
            if all(p[2] for p in pair):
                assert pair[0][2]!=pair[1][2] and all(p[8]>0 for p in pair)
                vs.extend(f(p[5]) for p in pair)
            else:
                assert all(p[2]==0 and p[5] is None and p[8]==0 for p in pair)
                ex.append([a['h'],a['code'],a['cfg'],edge,[p[0] for p in pair]])
    assert min(es)>0 and min(vs)>0
    results[g]={'files':len(scopes),'stats':stats,'vertexlessEdgeCount':len(ex),'vertexlessEdges':ex,
                'distinctVertexPairCount':len(es)-len(ex),'edgePrecisionWordsMetres':[min(es).hex(),max(es).hex()],
                'vertexPrecisionWordsMetres':[min(vs).hex(),max(vs).hex()]}
assert results['original']['vertexlessEdgeCount']==10 and results['net']['vertexlessEdgeCount']==5
assert results['original']['stats']['EDGE|positive']==966 and results['net']['stats']['EDGE|positive']==27
p=json.dumps(r,sort_keys=True,separators=(',',':')).encode()
print(json.dumps({'rawRoleDigest':sha256(p).hexdigest(),'cohorts':results},sort_keys=True,separators=(',',':')))
