import collections,json,lzma,sys
from pathlib import Path
s=Path(sys.argv[1])
q,=json.load(sys.stdin)
f,=q['frames'];planar=f.pop('planar')
prior,=[y for y in json.loads((s/'EXP1894/final.json').read_bytes()) if y['h']==q['h']]
assert prior==q
old=json.loads((s/'EXP1909/final.json').read_bytes())
assert old['h']==q['h'] and old['expanded']==f['expandedDigest'] and old['face']==1112
local=json.loads((s/'EXP1898/final.json').read_bytes())
local=next(x for x in local if x['h']==q['h'])
assert {y['transportFace'] for y in local['geometry']['localPlanes']}-{1112,2119}=={z['face'] for z in planar}
p=s/'EXP1522'
xz=b''.join(x.read_bytes() for x in sorted(p.glob('proof.part*.xz')))
cy,=[z for z in json.loads(lzma.decompress(xz)) if z['h']==q['h']]
bandRows={z['face']:z for z in cy['rows'] if z['status']=='strict exact annular band'}
bands=set(bandRows)
assert bands=={71,101,3265} and len(cy['rows'])==123
for z in planar:
    allUses=[u for l in z['loops'] for u in l['uses']]
    priorRims=[]
    for u in allUses:
        peer=u['peerFaceSavedId']
        if u['peerSupport']=='CYLINDER' and peer in bands:
            assert any(v['ring']==u['savedEdge'] for v in bandRows[peer]['rings'])
            assert u['savedFullRingWinding'] is not None and u['curveOwner']==u['edge']
            priorRims.append(dict(edge=u['edge'],savedEdge=u['savedEdge'],sourceBandSavedFace=peer))
    assert len(priorRims)==1
    z['priorExactCylinderRims']=priorRims
early=json.loads((s/'EXP1894/final.json').read_bytes())
c629=next(z for z in early if z['code']==629)
c1500=next(z for z in early if z['code']==1500)
inv=json.loads((s/'EXP2082/inventory.json').read_bytes())['solids']
oldest=min(i['saveCode'] for i in inv)
assert oldest==3400 and not c1500['frames'] and len(c629['frames'])==1

print(json.dumps(dict(h=q['h'],scope=q['selection'],source=f['source'],stream=f['streamDigest'],frame=f['expandedDigest'],
                      unresolved=f['unresolved'],priorExactLocalBands=sorted(bands),priorKnownBodyRefusalFace=1112,planar=planar,
                      legacyControlSummary=dict(oldestWholeSolidInventorySaveCode=oldest,
                         code629=dict(h=c629['h'],frame=c629['frames'][0]['expandedDigest'],priorStrictRefusal='EXP2255'),
                         code1500=dict(h=c1500['h'],recognizedOrdinaryNativeFrame=False))),
                 sort_keys=True,separators=(',',':')))
