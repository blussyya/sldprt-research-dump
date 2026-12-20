"""Keep new rounded sample fields separate from exact earlier chart labels."""
from bisect import bisect_left
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

source=Path(sys.argv[1])
charts=Path(sys.argv[2])
prior=[Path(q) for q in sys.argv[3:]]
assert len(prior)==4
checked={}
occupied=defaultdict(list)
p=json.loads(lzma.decompress(charts.read_bytes()))
for f in p['frames']:
    k=(f['h'],f['stream'],f['frame'])
    checked[k]=f
for pp in prior:
    for h,i,j,spans in json.loads(pp.read_bytes()):
        occupied[h,i,j].extend([s[:2] for s in spans])
for rs in occupied.values():
    rs.sort()
    assert all(p[1]<=q[0] for p,q in zip(rs,rs[1:]))

data=json.loads(source.read_bytes())
allSpans={}
C=Counter()
for f in data['frames']:
    h,i,j=(f[q] for q in ('h','stream','frame'));k=(h[:8],i,j)
    b=checked.pop((h,i,j))
    for q in ('streamDigest','expandedDigest','bytes','code','config'):
        assert f[q]==b[q]
    rows={p['curve']:p for p in b['records']}
    newer={}
    for c,ch,data,slot,n,a,z,kind,role in f['claims']:
        field=rows[c];assert (ch,data)==(field['chart'],field['data'])
        assert 0<=n<field['sampleCount'] and field['surfaceOrder'][slot][1]==kind
        if role=='position':
            domain=field['positionRange'];assert a==domain[0]+24*n and z==a+24
            name='intersectionChart.roundedLiteralPlanePositionBE64'
        else:
            domain=field['dataRange'];assert z==a+8
            assert role in ['u','v','axial'] and (a-domain[0])%8==0
            name='intersectionData.roundedLiteral'+kind.title()+role.title()+'MetresBE64'
        assert domain[0]<=a<z<=domain[1]
        v=occupied[k];pos=bisect_left(v,[z,0])
        if pos and v[pos-1][1]>a:
            assert any(x<=a and z<=y for x,y in v[:pos]), (a,z)
            C['preservedEarlier:'+role]+=1
            continue
        if (a,z) in newer:
            assert newer[a,z]==name
            C['duplicateWitness:'+role]+=1
            continue
        newer[a,z]=name
        C['newSpans:'+role]+=1;C['newBytes:'+role]+=z-a
    if newer:
        z=[[a,b,v,1744,'plain'] for (a,b),v in sorted(newer.items())]
        assert all(p[1]<=q[0] for p,q in zip(z,z[1:]))
        allSpans[k]=z
assert not checked
print(json.dumps([list(k)+[v] for k,v in sorted(allSpans.items())],separators=(',',':')))
print(json.dumps({'counts':dict(sorted(C.items())), 'frames':len(allSpans),
                 'priorDigests':[sha256(p.read_bytes()).hexdigest() for p in prior]},
                 separators=(',',':')),file=sys.stderr)
