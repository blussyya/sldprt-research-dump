import json
import lzma
import sys
from pathlib import Path
from collections import Counter
S,D=map(Path,sys.argv[1:])
out={}
for mode in ('original','net'):
    w={r['h']:r for r in json.load(lzma.open(S/'EXP2271'/f'{mode}.json.xz'))}
    a=json.load(lzma.open(D/f'{mode}.json.xz'))
    assert len(a)==len(w)
    counts=Counter();b=[]
    for r in a:
        old=w.pop(r['h'])
        assert all(r[k]==old[k] for k in ('digest','streamDigest','config','status','code','group'))
        counts.update(r['counts'])
        if r['rows']:b.append(r['h'])
    assert not w
    out[mode]=dict(frames=len(a),counts=counts,qualifyingFiles=b)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
