from pathlib import Path
import json,lzma,sys
from exact import inspect,full_nesting
s=Path(sys.argv[1])
v=json.load(sys.stdin)['rows']
E={r['h']:r for r in json.load(lzma.open(s/'EXP2048/census.json.xz'))['rows']}
out=[]
alias=json.loads(Path(sys.argv[3]).read_bytes())
inventory=json.loads((s/'EXP2082/inventory.json').read_bytes())['sheets']
F={r['h']:r for r in json.load(lzma.open(s/'EXP1619/original.json.xz'))['rows']}
novel=[]
for r in v:
    q=E[r['h']]
    assert all(r[k]==q[k] for k in ('cfgProof','cfg','sources','states','localDigest','primaryDigest'))
    probes=[]
    for ordinal,(m,n) in enumerate(zip(r['local'],q['local'],strict=True)):
        d=m.pop('diagnostic')
        assert m==n
        bb,=m['scope']['bodies']
        for label,role in [('ATOM_ID_2001','atom'),('BODY_IN_LIGHTWEIGHT_PERM','member'),('LAST_BODY_MODIFYING_FEATURE_ID','modifier')]:
            values=[x[3] for x in d['rawBodyAttributes'] if x[1]==label]
            assert values==([] if bb[role] is None else [bb[role]])
        rings=[]; nested=[]; identity=None
        for x in d['candidate']:
            raw_rings=[]
            for z in x['loops']:
                raw=z.pop('curve',None)
                if r['h'].startswith('47b2b860') and raw is not None:
                    assert z['exactOwnLinks'] and z['literalNoVertices'] and z['dummyNoLoop']
                    z['finiteDiagnostic']=inspect(raw,z['rawDepthType'],s)
                    raw_rings.append((z,raw))
                rings.append(z)
            if raw_rings:
                assert r['cfg']==0 and all(r['cfgProof'][k] for k in ('headerSelector','flagSelector','stampSelector','rosterNamesAgree'))
                selector=F[r['h']]
                assert selector['status']=='agrees' and selector['typedModels']==[0] and selector['selected']==selector['xml']==0
                y,=[a for a in alias if a['h']==r['h'] and a['config']==r['cfg'] and a['atom']==bb['atom'] and a['rawSectionFaceId']==x['faceId']]
                assert y['member']==bb['member']==1 and x['body']==bb['id'] and bb['ownerComplete']
                assert all(z['finiteDiagnostic']['endpointsEqualInRaw3D'] and z['finiteDiagnostic']['exactUnitOrthogonalPlane']
                           and z['finiteDiagnostic']['rawEndpointVsSavedTrimMetreBins']==[None,None] for z,g in raw_rings)
                check=full_nesting(raw_rings,x,s)
                assert check['status']=='complete exact nested loops and orientation'
                assert not any(e['fileSHA256']==r['h'] and e['config']==r['cfg'] and e['nativeBody'].get('index')==y['body'] for e in inventory)
                assert m['digest'] not in {e.get('expandedSourceSHA256') for e in inventory}
                identity=dict(frameOrdinal=ordinal,rawArchiveBody=x['body'],rawArchiveFace=x['face'],rawArchiveFaceNodeId=x['faceId'],
                      typedFeaturesConfig=selector['xml'],nativeAlias=y,archiveStart=m['at'],archiveEnd=m['end'])
                novel.append((r['h'],r['cfg'],m['digest'],y['body']))
                nested.append(check)

        probes.append(dict(frameOrdinal=ordinal,frame=m['digest'],archiveAtom=bb['atom'],kind=bb['kind'],member=bb['member'],ownerComplete=bb['ownerComplete'],faces=bb['faceCount'],planeCandidateRings=rings,wholePlaneTests=nested,certifiedArchiveIdentity=identity))
    out.append(dict(h=r['h'],config=r['cfg'],selector=r['sel'],selectorEvidence=r['cfgProof'],
             ordinaryPrimaryStreamDigest=r['primaryDigest'],ordinaryLocalBodiesStreamDigest=r['localDigest'],primaryHasNoBody=all(not x['scope']['bodies'] for x in r['sources']),
             historyHasNoBody=all(t['guarded'] and all(not x['scope']['bodies'] for x in t['steps']) for t in r['states']),
             archive=probes))
assert len(novel)==len(set(novel))==2
ring,=[r for r in out if r['h'].startswith('47b2b860')]
assert len(ring['archive'])==4
for i,id0 in ((0,2),(1,82)):
    y,=[z for z in alias if z['body']==id0]
    old,=[e for e in inventory if e['fileSHA256']==ring['h'] and e['nativeBody'].get('index')==id0]
    assert old['config']==y['config']==0 and ring['archive'][i]['archiveAtom']==y['atom']
    assert ring['archive'][i]['frame'] not in {q[2] for q in novel}
assert [x['certifiedArchiveIdentity']['frameOrdinal'] for x in ring['archive'] if x['certifiedArchiveIdentity']]==[2,3]
print(json.dumps(out,sort_keys=True,separators=(',',':')))
