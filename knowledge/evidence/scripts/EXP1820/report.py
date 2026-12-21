import json,lzma,sys
from pathlib import Path
s=Path(sys.argv[1]); x=json.load(sys.stdin)
assert len(x['frames'])==289
idx={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(s/'EXP1681/current-scope.json.xz'))}
old=json.load(open(s/'EXP1810/proof.json'))
rows=[];delta=[];observ=[]
for r in x['frames']:
    if not r['sweptHeads']:continue
    k=(r['h'],r['stream'],r['frame'])
    lay=idx[k]['labels']
    ranges=[];steps=[]
    for t in r['sweptHeads']:
        rr=t.pop('ranges')
        assert len(rr)==6
        for name,a,z,ident,width,shifts in rr:
            assert 0<a<z<=r['bytes'] and width==z-a==2
            assert [tag for lo,hi,tag,*_ in lay if lo<=a<z<=hi]==['plain']
            if name in ('B_CURVE.geometric_owner','SWEPT_SURF.section'):
                ranges.append([a,z,name+'.checkedReciprocalSweptSection',1820,'plain'])
        steps.append(rr)
    ranges.sort()
    assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    delta.append([r['h'][:8],r['stream'],r['frame'],ranges])
    rows.append({k:r[k] for k in ('h','stream','frame','code','config','expandedDigest','sweptHeads')})
    observ.append([*k,steps])
assert rows==old and sum(len(q[3]) for q in delta)==10
original=json.load(open(s/'EXP1779/residual-proof.json'))['remainingBySaveCode']['11000']
assert original['SWEPT_SURF.section|p']==10
print(json.dumps({'witnesses':observ,'proposal':delta,'staticPlain':20,
                  'sectionBytesMatchPublishedCoarseFieldTotal':10,
                  'priorUnionReplayed':False},separators=(',',':'),sort_keys=True))
