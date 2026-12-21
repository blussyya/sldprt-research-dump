import hashlib,json,lzma,sys
from collections import Counter
from pathlib import Path

p=Path(sys.argv[1])
paths={
 'membership':'EXP1448/checked.json.xz','planar':'EXP1587/proof.json.xz',
 'inventory':'EXP2082/inventory.json','lines':'EXP2032/screen.json','wrapper':'EXP2035/proof.json',
 'pairedCells':'EXP1886/verified.json','intervalCensus':'EXP2017/proof.json',
}
raw={k:(p/v).read_bytes() for k,v in paths.items()}
digests={k:hashlib.sha256(a).hexdigest() for k,a in raw.items()}
data={k:json.loads(lzma.decompress(a) if paths[k].endswith('.xz') else a) for k,a in raw.items()}
index={r['h']:r for r in data['membership']['rows']}
known={r['fileSHA256'] for k in ['solids','sheets','additionalSourceCases'] for r in data['inventory'][k]}
literal={r['h']:r for r in data['lines']}
w=data['wrapper']; wrapper=w['h']
assert len(data['planar'])==89 and len(literal)==57
used=set();counts=Counter();net=[];all_ids=[]
for r in data['planar']:
    h=r['h'];old=index[h]; cfg=r['config'];group=r['group'];code=r['code']; f=old['native']['faces']
    assert (old['group'],old['code'],old['sel']['selected'],old['native']['bodies'])==(group,code,cfg,1)
    if h in known:
        assert r['status'] in ('coplanar face pair left outside scope','exact embedded whole planar solid')
        counts[group,'in inventory']+=1
        continue
    assert r['status']=='exact planar line-loop refused'
    x=literal[h];used.add(h)
    assert (x['group'],x['code'],x['config'],x['counts'][0])==(group,code,cfg,f)
    if h==wrapper:
        assert (w['code'],w['config'])==(code,old['sel'])
        assert x['c']['notLiteralLine:TRIMMED_CURVE']==60
        assert w['counts']['nonunitEndpointOffEntireLine']==3
        why='ordered FIN point off complete typed wrapper LINE'
    else:
        assert x['c']['lineEndpointMiss']>0 and x['c'].get('wholeLine:parallelDisjoint',0)+x['c'].get('wholeLine:transverse',0)>0
        why='ordered FIN point off complete direct LINE'
    counts[group,why]+=1
    a=[h,cfg,code,f,why];all_ids.append(a)
    if group=='net' and code>=9000 and f>6:net.append(a)
assert used==set(literal)
assert sum(counts.values())==89
assert not any(r[0]==data['pairedCells']['h'] for r in [*net])
print(json.dumps({'counts':[list(k)+[v] for k,v in sorted(counts.items())],
 'sourceSHA256':digests,'netCode9000OrLaterMoreThanSixFaces':net,'allOutsideInventory':all_ids,
 'scope':'Published EXP1587 selected one-BODY planar cohort. No source geometry re-evaluated.',
 'pairedCellReferenceAffectsPreferredSubset':False,'intervalCensusJoinedScopes':data['intervalCensus']['identicalReferenceScopes']},separators=(',',':')))
