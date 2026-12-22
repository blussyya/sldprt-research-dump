from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1]); g=json.load(sys.stdin)
old={a['h']:a for a in json.load(lzma.open(S/'EXP2412/proof.json.xz'))}
assert len(g)==len(old)==1178
grouped={}
for name in ('original','net'):
    group=[a for a in g if a['group']==name]
    R={}
    for key in ('counts','unresolved','roleKinds','rawPointers','nullEdges','finAlternatives'):
        c=Counter()
        for a in group:c.update(a[key])
        R[key]=c
    R.update({'files':len(group),'saveCodes':sorted({v['code'] for v in group}),
              'filesWithLiteralNullEdgeCarrier':sum(bool(x['edgeExamples']) for x in group)})
    assert sum(R['nullEdges'].values())==R['counts']['EDGE.curve=null']
    assert R['rawPointers']['resolved']+R['rawPointers']['literalNull']==R['rawPointers']['twoByte']+R['rawPointers']['fourByte']
    assert not R['unresolved'] and not R['rawPointers']['unresolved']
    grouped[name]=R
for v in g:
    p=old.pop(v['h'])
    assert all(v[k]==p[k] for k in ('group','code','cfg','stream','expandedDigest','primaryFaceCount','rawFaceCount'))
assert not old
packed=json.dumps(g,sort_keys=True,separators=(',',':')).encode()
print(json.dumps({'rawGraphScopeDigest':sha256(packed).hexdigest(),'cohort':grouped},sort_keys=True,separators=(',',':')))
