from pathlib import Path
import hashlib,json,lzma,sys

S,D=map(Path,sys.argv[1:3])
raw=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
assert hashlib.sha256(raw).hexdigest()==json.loads((S/'EXP2029/counts.json').read_text())['residualSHA256']
L={tuple(r[:3]):r[3] for r in map(json.loads,raw.splitlines())}
proof=json.loads((D/'plane-final.json').read_text())
witnesses=json.loads((D/'cross.json').read_text())
checked={tuple(r[:6]):r for r in witnesses}
p=[]
for h,i,j,c,k,a,shift,swap,other,adj,echo in proof['positives']:
    assert len(h)==64 and h.startswith('a4ecc6f5') and i==j==0
    assert not any([*shift,swap,other,*adj])
    r=checked.pop((h,i,j,c,k,a))
    assert len(r[7])==67 and not any(v[2] for v in r[7])
    for z,uv in ((a,'U'),(a+8,'V')):
        hit=[(lo,hi,prop,tp) for lo,hi,prop,tp in L[h,i,j] if lo<=z and z+8<=hi]
        [(lo,hi,prop,tp)]=hit
        assert (prop,tp)==('INTERSECTION_DATA.values','f')
        p.append([z,z+8,'localChart.splineCommonDomain'+uv+'WitnessBE64',2278,'plain'])
assert not checked and len(p)==20
p.sort()
assert all(a[1]<=b[0] for a,b in zip(p,p[1:]))
for d in sorted(S.glob('EXP*')):
    ns=d.name.removeprefix('EXP')
    if not ns.isdigit() or not 2029<int(ns)<2278:
        continue
    for q in d.glob('delta.json*'):
        content=q.read_bytes()
        if q.suffix=='.xz':
            content=lzma.decompress(content)
        for HH,I,J,R in json.loads(content):
            if (HH,I,J)!=(h,i,j):continue
            assert all(not (a<y and x<b) for a,b,*_ in p for x,y,*_ in R)
base=json.loads((S/'EXP2264/ledger.json').read_text())['offsetNamespaces']
assert base['optionalLocalBodies']==77832 and base['optionalIntersectionData']==70784
delta=sum(b-a for a,b,*_ in p)
updated={**base,'optionalLocalBodies':base['optionalLocalBodies']-delta,
         'optionalIntersectionData':base['optionalIntersectionData']-delta}
print(json.dumps({'delta':[[h,i,j,p]],'optionalBytesAdded':delta,'offsetNamespaces':updated},sort_keys=True,separators=(',',':')))
