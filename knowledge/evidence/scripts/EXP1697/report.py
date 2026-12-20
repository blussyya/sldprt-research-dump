"""Prove the new carrier slots against the exact seven-map LocalBodies union."""
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

S,R,raw,out=map(Path,sys.argv[1:])
spec=spec_from_file_location('prior_union',S/'EXP1693/union.py')
union=module_from_spec(spec)
spec.loader.exec_module(union)
load=union.load
key=union.key
base={key(r):r for r in load(S/'EXP1670/proof.json.xz')['frames']}
scope={key(r):r for r in load(S/'EXP1681/current-scope.json.xz')}
old=load(S/'EXP1691/proof.json.xz')
new=load(raw)
aliases={}
for r in new['frames']:
    aliases[key(r)]=r.pop('alias')
assert len(base)==len(scope)==len(aliases)==289
assert new==old
assert sum(map(len,aliases.values()))==43
assert old['outcomes']['edge.curve.refused.otherSameBodyOwner']==43
specs=[('geometry',1670),('topology',1681),('syntax',1685),('attributes',1687),('precision',1690),('carriers',1691)]
indices=[union.Index(name,S/f'EXP{n}/proof.json.xz',R/f'{name}.ndjson',base) for name,n in specs]
chart=load(S/'EXP1689/overlay.json')
chart_proof={key(r):r for r in load(S/'EXP1689/proof.json.xz')['frames']}
short={(h[:8],i,j):(h,i,j) for h,i,j in base}
chart_scope={}
for h,i,j,spans in chart:
    k=short[h,i,j]
    f=chart_proof[k]
    assert all(f[x]==base[k][x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
    assert [[a,z,role,1689,'plain'] for a,z,role in f['candidateSpans']]==spans
    chart_scope[k]=spans
assert chart_scope.keys()==chart_proof.keys()
b=lzma.decompress((S/'EXP1692/delta.json.xz').read_bytes())
assert sha256(b).hexdigest()==load(S/'EXP1692/counts.json')['deltaSHA256']
assert all((h,i,j) not in short for h,i,j,_ in json.loads(b))
counts=Counter()
by_code=Counter()
rows=[]
applied=[]
for k,w in sorted(aliases.items()):
    if not w:continue
    sc=scope[k]
    h,i,j=k
    static=[[a,z,label] for a,z,label,*_ in sc['labels'] if label!='plain']
    overlays=sorted([*static,*[x for ix in indices for x in ix.frame(k)],*chart_scope.get(k,[])])
    union.checks(overlays,sc['bytes'])
    counted=[]
    for r in w:
        counts['candidate']+=1
        rows.append([h,i,j,r])
        if r['reason']:
            counts[r['reason']]+=1
            continue
        assert r['seedType']==16 and r['ringSize']==len(r['chain'])>1
        assert r['chain'][0][0]==r['seed'] and any(a==r['id'] for a,*_ in r['chain'])
        assert len({x[0] for x in r['chain']})==r['ringSize']
        assert not any(r['tests']) and len(r['tests'])==4 and r['rawWitnessSlots']==3+4*r['ringSize']
        counts['rawWitnessSlots']+=r['rawWitnessSlots']
        a,z=r['at'],r['at']+r['width']
        assert 0<=a<z<=sc['bytes'] and r['width'] in (2,4)
        assert not any(x<z and a<y for x,y,*_ in overlays)
        assert any(x<=a<z<=y and label=='plain' for x,y,label,*_ in sc['labels'])
        counted.append([a,z,'localCarrier.EDGE.curve.sameBodyOnCurveRingAlias',1697,'plain'])
        counts['accepted']+=1
        counts['acceptedBytes']+=z-a
        counts['wholeShiftComparisons']+=4
        counts['ringLength'+str(r['ringSize'])]+=1
        counts['width'+str(r['width'])]+=1
        counts['target'+r['kind']]+=1
        by_code[sc['code']]+=1
    if counted:
        counted.sort()
        union.checks(counted,sc['bytes'])
        applied.append([h[:8],i,j,counted])
delta=(json.dumps(applied,separators=(',',':'))+'\n').encode()
out.write_bytes(delta)
print(json.dumps(dict(counts=counts,byCode=by_code,deltaSHA256=sha256(delta).hexdigest(),
                      acceptedFrames=len(applied),unionSHA256=sha256((S/'EXP1693/proof.json').read_bytes()).hexdigest(),
                      rows=rows),sort_keys=True,separators=(',',':')))
