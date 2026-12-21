from collections import Counter
from pathlib import Path
from hashlib import sha256
import lzma,json,re,sys
proof,residual=map(Path,sys.argv[1:])
raw=lzma.decompress(residual.read_bytes())
assert sha256(raw).hexdigest()=='6e1cfd0cd6f914e9f98066c45ed46a4fc549105a67afbdb94026e53794169a04'
S={(h,i,j):[x for x in rr if x[2].startswith('FIN.')] for h,i,j,rr in map(json.loads,raw.splitlines())}
assert len(S)==289
W={k:v for k,v in S.items()if v}
K={'FIN.sense':'standaloneVertexLoopSenseLiteral',
   'FIN.other':'standaloneVertexLoopNullOther',
   'FIN.edge':'standaloneVertexLoopNullEdge',
   'FIN.curve':'standaloneVertexLoopNullCurve'}
delta=[]; C=Counter()
for record in json.loads(proof.read_bytes()):
    key=tuple(record[x] for x in ('h','stream','frame'))
    assert re.fullmatch(r'[0-9a-f]{64}',key[0]) and all(isinstance(i,int) for i in key[1:])
    assert sorted(x[:4] for x in record['fields'])==sorted(W.pop(key))
    assert {x[2] for x in record['fields']}==K.keys()
    assert record['paired']
    spans=[]
    for a,z,k,t,w,controls in record['fields']:
        assert (z-a,t,w)==((1,'c','?') if k=='FIN.sense' else (2,'p',0))
        assert not any(x and y for x,y in controls)
        C[k]+=z-a
        spans.append([a,z,'localFIN.'+K[k],2027,'plain'])
    spans.sort()
    assert all(a[1]<=b[0]for a,b in zip(spans,spans[1:]))
    delta.append([*key,spans])
assert not W and len(delta)==3 and sum(C.values())==21
print(json.dumps(sorted(delta),separators=(',',':')))
