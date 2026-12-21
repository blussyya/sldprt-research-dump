from collections import Counter
import json,lzma,sys
A=json.load(sys.stdin)
with lzma.open(sys.argv[1]) as f:B=json.load(f)
C=Counter()
for a,b in zip(A,B,strict=True):
    for k in ['h','code','config','stream','frame','expandedDigest','streamDigest','bytes']:
        assert a[k]==b[k]
    c=a['counts'];q=b['counts']
    for k,n in [('null','next literal null'),('localTyped','next typed ATTRIB_DEF'),('unresolved','next typed unresolved'),('width2','next width 2'),('width4','next width 4')]:
        assert c.get(k,0)==q.get(n,0)
    C.update(c)
assert len(A)==289
print(json.dumps(dict(counts=dict(sorted(C.items())),frames=A),separators=(',',':')))
