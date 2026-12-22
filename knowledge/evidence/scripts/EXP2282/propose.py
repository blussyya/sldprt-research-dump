from pathlib import Path
from hashlib import sha256
import json,lzma,sys

S,D,here=map(Path,sys.argv[1:4])
raw=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
assert sha256(raw).hexdigest()==json.loads((S/'EXP2029/counts.json').read_text())['residualSHA256']
L={tuple(v[:3]):v[3] for v in map(json.loads,raw.splitlines())}
before=json.loads((D/'ledger.json').read_text())
rows=json.loads((here/'proof.json').read_text())
ct={tuple(r[:6]):r for r in json.loads((here/'controls.json').read_text())}
slots=[]
for h,i,f,c,n,a,d,v in rows:
    assert h.startswith('a4ecc6f5') and i==f==0 and not d.get('unresolved')
    if v is None:
        assert d['boxes'] in (3,21)
        continue
    g=ct.pop((h,i,f,c,n,a))
    assert len(g[8])==6 and len(g[9])==2 and len(g[10])==67
    assert not any([g[6],g[7],*g[8],*g[9],*(a[1] for a in g[10])])
    expected=[[h,i,f,[[z,z+8,'localChart.splineCommonDomain'+axis+'WitnessBE64',2282,'plain'] for z,axis in ((a,'U'),(a+8,'V'))]]]
    slots.extend(expected[0][-1])
assert not ct and len(slots)==4 and len({q[0] for q in slots})==4
slots.sort()
for a,b,*_ in slots:
    [(x,y,kind,t)]=[(x,y,kind,t) for x,y,kind,t in L[h,i,f] if x<=a and b<=y]
    assert (kind,t)==('INTERSECTION_DATA.values','f')
    for hh,ii,ff,rr in before['delta']:
        if (h,i,f)==(hh,ii,ff):
            assert not any(a<y and x<b for x,y,*_ in rr)
    for exp in (2084,2107,2110):
        for hh,ii,ff,rr in json.loads((S/f'EXP{exp}/delta.json').read_text()):
            if (hh,ii,ff)==(h,i,f):
                assert not any(a<y and x<b for x,y,*_ in rr)
base=before['offsetNamespaces']
delta=sum(z-a for a,z,*_ in slots)
assert delta==32
n={**base,'optionalLocalBodies':base['optionalLocalBodies']-delta,
   'optionalIntersectionData':base['optionalIntersectionData']-delta}
print(json.dumps(dict(delta=[[h,i,f,slots]],optionalBytesAdded=delta,offsetNamespaces=n),sort_keys=True,separators=(',',':')))
