"""Keep only exact comparisons from the distinct same-stamp native sources."""
import json, lzma, sys
from pathlib import Path
P=Path(sys.argv[1])
raw=json.load(sys.stdin)
prior={r['h']:r for r in json.load(lzma.open(P/'EXP1702/proof.json.xz'))['rows']
       if r.get('active') and not r['active']['unique']}
assert len(prior)==len(raw)==3
comparisons=[]
for part in raw:
    q=prior.pop(part['h'])
    assert part['group']==q['g'] and part['code']==q['c'] and part['selected']==q['active']['id']
    assert [c['id'] for c in part['configs']]==q['activeCandidateIds']
    by={c['id']:c for c in part['configs']}
    if part['h'].startswith('fcc559b2'):
        a,b=by[0],by[1]
        assert all(c['rooted'] and c['bodyTypes']==[1] for c in (a,b))
        assert a['topCounts']==b['topCounts'] and a['radialSHA256']!=b['radialSHA256']
        aa,bb=({t['faceRole'][0]:t for t in c['bands']} for c in (a,b))
        assert aa.keys()==bb.keys()=={61,76}
        for i in sorted(aa):
            x,y=aa[i],bb[i]
            assert x['completeTwoRims'] and y['completeTwoRims']
            assert x['faceRole']==y['faceRole']
            for t in (x,y):
                assert all(len(f)==5 for f in t['rims'])
            if i==61:
                assert x['proof']['status']=='strict exact annular band'
                assert y['proof']['status']=='radius word differs'
            else:
                assert x['proof']['status']==y['proof']['status']=='strict exact annular band'
            sameShape = [z[:4]+z[4][:3] for z in x['rims']]==[z[:4]+z[4][:3] for z in y['rims']]
            change=int(x['radius'],16)-int(y['radius'],16)
            changedSupport=change!=0
            eq=[[z[4][3]==t['radius'] for z in t['rims']] for t in (x,y)]
            changes=[]
            for r,z in zip(x['rims'],y['rims']):
                diff=int(r[4][3],16)-int(z[4][3],16)
                changes.append([bool(diff),None if not diff else abs(diff).bit_length()-1-1074])
            comparisons.append(dict(faceTransport=i,supportDifferent=changedSupport,equalRimRadiiByConfiguration=eq,
               changedRims=changes,supportGapExponent=None if not change else abs(change).bit_length()-1-1074,
               sameRawRimIndexLayout=sameShape))
    for c in part['configs']:
        for c0 in c.get('bands',[]):
            c0.pop('radius')
            for j in c0['rims']:j[-1]=j[-1][:3]
assert not prior
assert len(comparisons)==2
assert any(r['supportDifferent'] or any(x[0] for x in r['changedRims']) for r in comparisons)
print(json.dumps(dict(scopes=raw,comparison=comparisons),sort_keys=True,separators=(',',':')))
