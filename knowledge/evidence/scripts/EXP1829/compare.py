from collections import Counter
from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1])
def proof(n,f):
    q=p/f'EXP{n}'/f
    b=q.read_bytes()
    return json.loads(lzma.decompress(b) if q.suffix=='.xz' else b)

def body(corpus):
    b=proof(1800,corpus+'.json.xz')
    types=[r for f in b for r in f['rows']]
    found=Counter(r['code'] for r in types)
    assert set(found)<={1,3}
    assert all(r['topology']==('face plus solid region' if r['code']==1 else 'faces with void regions only') for r in types)
    return dict(found)

def surface(corpus):
    forms=proof(1809,corpus+'.json')
    seen=Counter((r['form'][1],r['self'][1]) for f in forms for r in f[-1])
    assert set(x for x,_ in seen)<={2,7,9,11}
    assert set(y for _,y in seen)<={1,2}
    endpoints=proof(1808,corpus+'.json.xz')
    marks=Counter(r['marker'] for f in endpoints for r in f[-1])
    assert all(r['status']=='finite' and r['order']=='increasing' for f in endpoints for r in f[-1])
    assert set(marks)<={'B','D','P'}
    return dict(formAndSelfCheck=[[a,b,c] for (a,b),c in sorted(seen.items())],markers=dict(marks))

def limits():
    old=proof(1807,'proof.json')['original']
    counts=Counter(x[3] for f in old['rows'] for x in f['limits'])
    assert dict(counts)=={'H':8,'L':672,'T':6,'B':2}
    return counts

out=dict(Original=dict(body=body('original'),surface=surface('original'),limits=limits()),
         Net=dict(body=body('net'),surface=surface('net')))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
