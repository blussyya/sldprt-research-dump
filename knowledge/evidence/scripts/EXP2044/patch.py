from collections import defaultdict
from hashlib import sha256
import importlib.util
import json
import lzma
from pathlib import Path
import sys

s,scope,proof,out=map(Path,sys.argv[1:])
spec=importlib.util.spec_from_file_location('atlas1702',s/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=json.loads(scope.read_text())['rows']
keys={(h[:8],i):(a,z,l,r,n)for h,i,c,a,z,l,r,n,_ in rows}
base={(h,i):rs for h,i,rs in m.read(186,'ledger')if (h,i) in keys}
assert set(base)==set(keys)
later=(1908,1921,1934,1941,1946,1990,1991,1996,1998,2004,2008,2014,2021,2024,
       2033,2034,2036,2038,2040,2042)
for exp in m.ATLAS_DELTAS+later:
    if exp<=1702:
        items=m.checked(exp,'delta')
    else:
        x=next((s/f'EXP{exp}').glob('delta.json*'));bb=x.read_bytes()
        items=json.loads(lzma.decompress(bb)if x.suffix=='.xz'else bb)
    for h,i,j,spans in items:
        x=(h,i)
        if j is None and x in keys:
            base[x]=m.merge(base[x],spans,keys[x][-1])

for k,v in base.items():
    a,z,before,after,n=keys[k]
    assert any(p0==a and p1>p0 and p1<=z and lbl=='outside' for p0,p1,lbl,*_ in v)
    assert any(p1==a and lbl==before for p0,p1,lbl,*_ in v)
    assert any(p0==z and lbl==after for p0,p1,lbl,*_ in v)
    assert sum(min(p1,z)-max(p0,a)for p0,p1,lbl,*_ in v if p0<z and a<p1 and lbl=='outside')==z-a
found=json.loads(proof.read_text())
assert [(r['code'],r['config'],r['nativeFaceCount'],r['nativeFaceNamingShapes'],len(r['hits'])) for r in found]==[
    (3400,6,13,{'5':13},2),(1950,0,189,{'2':190},6)]
assert [len(q['native']) for q in found[0]['hits']]==[11,2]
assert all(q['isKeywordType'] for q in found[0]['hits'])
assert all(not q['native'] and not q['isKeywordType'] for q in found[1]['hits'])
outd=[]
for x in found:
    h=x['sha'][:8]; i=x['stream']; want=[]
    for t in x['hits']:
        n,e,p=t['nodeTag'],t['nameEnd'],t['idAt']
        assert p==e+8 and t['eventOffsets'] and not t['idShiftMatches'] and not any(t['stampShiftMatches'].values())
        if t['startClass'] is not None:
            want.append([t['startClass'],n,'legacyNamedFeature.literalClassDeclaration',2044,'outside'])
        want.extend([[n,n+2,'legacyNamedFeature.nodeClassTag',2044,'outside'],
                     [n+2,e,'legacyNamedFeature.countedName',2044,'outside'],
                     [p,p+4,'legacyNamedFeature.idLE32',2044,'outside']])
    want.sort()
    assert all(x[1]<=y[0] for x,y in zip(want,want[1:]))
    m.merge(base[h,i],want,keys[h,i][-1])
    outd.append([h,i,None,want])
b=(json.dumps(outd,separators=(',',':'))+'\n').encode();out.write_bytes(b)
n=sum(y-x for *_,rows in outd for x,y,*_ in rows)
prior=json.loads((s/'EXP2040'/'counts.json').read_text())
rf=json.loads((s/'EXP2042'/'delta.json').read_text())
done=sum(y-x for *_,rows in rf for x,y,*_ in rows);assert done==704
print(json.dumps(dict(deltaSHA256=sha256(b).hexdigest(),newCheckedRoleBytes=n,prior='EXP2042',
 remainingConfigN=prior['remainingConfigN']-n,remainingResolvedFeatures=prior['remainingResolvedFeatures']-done,
 remainingBytes=dict(extracted=prior['remainingBytes']['extracted']-done-n,expanded=prior['remainingBytes']['expanded'])),
 sort_keys=True,separators=(',',':')))
