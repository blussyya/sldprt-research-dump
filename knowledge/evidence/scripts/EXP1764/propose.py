"""Bind chart header slots to the previously checked logical compact records."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys
p,c=map(Path,sys.argv[1:])
base={(f['h'],f['stream'],f['frame']):f for f in json.loads(lzma.decompress(c.read_bytes()))['frames']}
frames=json.loads(lzma.decompress(p.read_bytes()))
C=Counter()
out=[]
for f in frames:
    h,i,j=k=(f['h'],f['stream'],f['frame'])
    g=base.pop(k)
    assert all(f[key]==g[key] for key in ('bytes','streamDigest','expandedDigest','offsets','code','config'))
    R={(r['chart'],r['curve'],r['data']):r for r in g['records']}
    rows=[]
    for q in f['rows']:
        old=R.pop((q['chart'],q['curve'],q['array']))
        assert q['n']==old['sampleCount'] and q['surfaces']==[x[1] for x in old['surfaceOrder']]
        assert len(q['inspected'])==5 and q['inspected'][-1][2]==old['positionRange'][0]
        for k,a,z,v in q['inspected']:
            assert k in ('base_parameter','base_scale','chordal_error','angular_error','parameter_error')
            assert 0<=a<z<=old['positionRange'][0] and z-a==8*len(v)
            for t,w in enumerate(v):
                role='LiteralNull' if w['literal']=='null' else 'DeclaredValue'
                part='.'+str(t) if len(v)==2 else ''
                rows.append([a+8*t,a+8*(t+1),'compactChart.'+k+part+'.'+role+'BE64',1764,'plain'])
                C['spans']+=1;C['bytes']+=8;C[k+'|'+w['literal']]+=1
    assert not R
    rows.sort()
    assert all(p[1]<=q[0] for p,q in zip(rows,rows[1:]))
    out.append([h[:8],i,j,rows])
assert not base and len(out)==14 and C['spans']==2088 and C['bytes']==16704
print(json.dumps(sorted(out),separators=(',',':')))
print(json.dumps(dict(C),sort_keys=True,separators=(',',':')),file=sys.stderr)
