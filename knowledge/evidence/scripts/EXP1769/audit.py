"""Join published exact source certificates without opening model files."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import lzma
import sys

base,later=map(Path,sys.argv[1:3])
inputs={}

def read(exp,name='proof.json.xz',root=base):
    directory=root/f'EXP{exp}'
    files=sorted(directory.glob('proof.part*.xz')) if name=='proof.json.xz' else []
    files=files or [directory/name]
    buf=[]
    for p in files:
        byte=p.read_bytes()
        key=f'EXP{exp}/{p.name}'
        inputs[key]=hashlib.sha256(byte).hexdigest()
        buf.append(byte)
    raw=b''.join(buf)
    return json.loads(lzma.decompress(raw) if name.endswith('.xz') else raw)

def key(r):
    return r['h'],r['config']

def keyed(rows,predicate):
    r=[x for x in rows if predicate(x)]
    d={key(x):x for x in r}
    assert len(r)==len(d)
    return d

def status(rows,name):
    return keyed(rows,lambda x:x.get('status')==name)

def check(join,src):
    assert join['group']==src['group'] and join['code']==src['code']

membership={(x['h'],x['sel']['selected']):x for x in read(1448,'checked.json.xz')['rows'] if x.get('native')}
manifest=read(1602,'manifest.json')
solid=[]
sheet=[]
convex=status(read(1573),'exact whole selected convex hull')
prisms=status(read(1579),'exact whole linear prism')
coax=keyed(read(1581),lambda x:(x.get('meridian') or {}).get('status')=='exact stepped meridian')
simple=keyed(read(1575),lambda x:x.get('status','').startswith('exact whole '))
cones=keyed(read(1578),lambda x:(x.get('meridian') or {}).get('status')=='exact stepped meridian')
periodic=keyed(read(1576),lambda x:x.get('status','').startswith('exact whole '))
mixed=status(read(1582),'exact mixed straight-and-round profile extrusion')
planar=status(read(1587),'exact embedded whole planar solid')
tubes=status(read(1595),'complete disjoint exact coaxial shells')
hemisphere=status(read(1600,'proof.json'),'exact whole tangent hemisphere shell')
bounded=status(read(1605),'exact bounded torus whole shell')

def add(rows,r,support,exp,body,faces,additional=()):
    k=key(r)
    src=membership[k]; check(r,src)
    n=src['native']
    assert n['errors']==0 and faces>0 and (body is None or body>0)
    if body is None:
        assert n['bodies']==1
    rows.append({'fileSHA256':k[0],'config':k[1],'saveCode':src['code'],'corpus':src['group'],'family':support,
                 'nativeBody':{'selector':'soleSelectedNativeBody'} if body is None else
                              {'selector':'sourceProofBodyIndex','index':body},
                 'faceCount':faces,'wholeProof':f'EXP{exp}','independentEarlierProofs':[f'EXP{i}' for i in additional]})

for m in manifest['parts']:
    k=(m['file'],m['config'])
    family=m['family']; body_count=m['bodies']; face_count=m['faces']
    a=membership[k]; n=a['native']
    assert (a['group'],a['code'],n['bodies'],n['faces'],n['errors'])==(m['cohort'],m['version'],body_count,face_count,0)
    old=[]
    if k in tubes:
        q=tubes[k]; check(q,a)
        assert family=='separated coaxial tubes' and len(q['coaxial'])==body_count==3
        assert sum(x['faces'] for x in q['coaxial'])==face_count
        assert len(q['boxPairs'])==3 and all(x['tubeSeparation'][0] in (-1,1) for x in q['boxPairs'])
        for x in q['coaxial']:
            assert x['solidFaceChain']==x['voidReversedFaceChain'] and x['ringCount']==4
            add(solid,q,family,1595,x['body'],x['faces'])
        continue
    assert body_count==1
    if family in ('convex line-and-plane','other linear prism'):
        q=prisms[k]; assert q['certificates'][0]['faces']==face_count
        exp=1579; b=None
        if k in convex:
            assert family=='convex line-and-plane' and convex[k]['faceCount']==face_count
            old.append(1573)
    elif k in coax:
        q=coax[k]; p=q['meridian']; exp=1581; b=p['body']
        assert q['faces']==face_count and p['solidFaceChain']==p['voidReversedFaceChain']
        if k in simple:
            assert simple[k]['rawBody']==b and simple[k]['faceCount']==face_count
            old.append(1575)
        if k in cones:
            assert cones[k]['meridian']['body']==b
            old.append(1578)
    elif family in ('sphere','torus'):
        q=periodic[k]; exp=1576; b=q['rawSolidBody']
        assert face_count==1 and q['kind']==family and q['reverseFaceSenseRefused']
    elif family=='mixed prism with holes':
        q=mixed[k]; exp=1582; b=None
        assert q['certificates'][0]['faces']==face_count
    elif family=='embedded planar boundary':
        q=planar[k]; exp=1587; b=None
        assert q['faces']==face_count and q['checks']['facePairs']==face_count*(face_count-1)//2
    elif k in hemisphere:
        q=hemisphere[k]; exp=1600; b=q['body']
        assert q['solidFaceChain']==q['voidReversedFaceChain'] and len(q['solidFaceChain'])==face_count
        assert q['sphere']['retainsNativeSphereRadius']
    else:
        raise AssertionError(family)
    check(q,a)
    add(solid,q,family,exp,b,face_count,old)
assert len(solid)==113 and len({(r['fileSHA256'],r['config']) for r in solid})==111
for k,q in bounded.items():
    a=membership[k]; check(q,a)
    assert (a['native']['bodies'],a['native']['faces'])==(1,q['faceCount'])
    assert q['solidFaceChain']==q['voidReversedFaceChain'] and len(q['torusArcs'])==2
    assert not any((r['fileSHA256'],r['config'])==k for r in solid)
    add(solid,q,'bounded torus rotational shell',1605,q['body'],q['faceCount'])
for q in read(1610):
    if q['status']!='exact one-face open planar sheet':
        continue
    assert q['topologyComplete'] and q['faceCount']==1 and q['edgeCount']==q['vertexCount']==q['activeCount']==4
    assert q['inactive']=={'null/null':4} and q['holes']==0 and len(q['loopDigests'])==1
    add(sheet,q,'one-face planar quadrilateral',1610,q['body'],1)
for q in read(1658,'band.json',later):
    q=dict(q,group='original')
    assert q['exact'] and q['faceIdentity']['uniqueSameBody'] and q['windingFits'] and not q['reversedBoundaryControl']
    assert len(q['boundary'])==2 and all(x['frame'] and x['axis'] and x['radiusExact'] and not x['perturbedRadiusExact'] for x in q['boundary'])
    add(sheet,q,'one-face open cylindrical band',1658,q['body'],1)
assert Counter(r['wholeProof'] for r in sheet)=={'EXP1610':13,'EXP1658':2}
keys=lambda rows:{(r['fileSHA256'],r['config'],r['nativeBody'].get('index')) for r in rows}
assert len(keys(solid))==len(solid)==114 and len(keys(sheet))==len(sheet)==15 and keys(solid).isdisjoint(keys(sheet))
def summarize(rows):
    files={r['fileSHA256'] for r in rows}
    codes={r['saveCode'] for r in rows}
    per=Counter((r['family'],r['corpus'],r['wholeProof']) for r in rows)
    cohorts=Counter(r['corpus'] for r in rows)
    return {'bodies':len(rows),'files':len(files),'saveCodes':sorted(codes),'bodiesByCorpus':cohorts,
            'familyCounts':[[*k,v] for k,v in sorted(per.items())],
            'knownSourceBodyIndices':sum('index' in r['nativeBody'] for r in rows)}
assert (summarize(solid)['files'],len(summarize(solid)['saveCodes']))==(112,19)
print(json.dumps({'solidSummary':summarize(solid),'sheetSummary':summarize(sheet),'inputs':inputs,
                  'solids':sorted(solid,key=lambda r:(r['fileSHA256'],r['config'],r['nativeBody'].get('index',0))),
                  'sheets':sorted(sheet,key=lambda r:(r['fileSHA256'],r['config'],r['nativeBody']['index']))},
                 sort_keys=True,indent=2))
