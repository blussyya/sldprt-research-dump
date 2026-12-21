"""Join the frozen whole-native inventory and new exact public hold-outs."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1])
def evidence(n,name):
    d=p/f'EXP{n}'
    checks={f:h for h,f in [line.split(maxsplit=1) for line in (d/'SHA256SUMS').read_text().splitlines()]}
    b=(d/name).read_bytes()
    h=sha256(b).hexdigest()
    assert h==checks[name]
    return json.loads(lzma.decompress(b) if name.endswith('.xz') else b),h
old,oldsha=evidence(1769,'inventory.json')
new,newsha=evidence(1875,'proof.json')
man,mansha=evidence(1875,'manifest.json')
baseline=json.load(lzma.open(p/'EXP1448/checked.json.xz'))
priorHashes={x['h'] for x in baseline['rows']}
key=lambda q:(q['fileSHA256'],q['config'],q['nativeBody'].get('index'))
oldkey={key(q) for q in old['solids']+old['sheets']}
assert len(oldkey)==129 and old['solidSummary']['bodies']==114 and old['sheetSummary']['bodies']==15

def hashes(x):
    if isinstance(x,dict):
        for a,b in x.items():
            if a.lower() in ('sha256','filesha256','h') and isinstance(b,str) and len(b)==64:
                yield b
            yield from hashes(b)
    elif isinstance(x,list):
        for t in x:yield from hashes(t)
assert not {q['h'] for q in new}&priorHashes
given=set(hashes(man))
assert len(new)==5 and {q['h'] for q in new}<=given
more=[]; refused=[]
for q in new:
    t=q['top']
    assert q['config']==0 and q['code']==16000 and q['body']==2
    assert t['typedBodyType']==1 and not t['failures'] and t['regions']==t['shells']==2
    assert t['roles']['twoAttachedFINs']==t['edges'] and 'literalOpenPeer' not in t['roles']
    assert all(a[1]==1 and a[2]==[1,None] for a in t['regionShells'])
    assert t['vertexLinks'].get('interiorCycle',0)==t['vertices']
    C=q.get('convex') or {}; M=q.get('meridian') or {}
    cs=C.get('status')=='exact whole selected convex hull'
    ms=M.get('status')=='exact stepped meridian'
    assert not (cs and ms)
    if cs:
        assert (C['faceCount'],C['edgeCount'],C['vertexCount'])==(6,12,8)
        assert C['locationTests']==48 and C['strictInteriorSideTests']==24 and C['hullTriples']==56
        methods=['EXP1573 convex hull','EXP1843 raw incidence']
        family='convex line-and-plane'
    elif ms:
        assert M['body']==q['body'] and M['clockwise'] and M['reversedOrderWouldFail']
        assert M['ringCount']==2 and M['nonadjacentTests']==2 and q['surfaces']=={'PLANE':2,'CYLINDER':1}
        assert M['solidFaceChain']==M['voidReversedFaceChain']
        methods=['EXP1522 exact cylindrical band','EXP1581 oriented meridian','EXP1843 raw incidence']
        family='cylinder'
    else:
        counts=q['rawAudit']['counts']
        misses={k:v for k,v in counts.items() if k.endswith(':miss') and v>0}
        assert misses
        refused.append(dict(fileSHA256=q['h'],saveCode=q['code'],config=q['config'],rawBody=q['body'],strictOffSupportUses=misses))
        continue
    assert not any(k.endswith(':miss') for k in q['rawAudit']['counts'])
    o=dict(fileSHA256=q['h'],config=q['config'],saveCode=q['code'],nativeBody=dict(index=q['body'],selector='sourceProofBodyIndex'),
           corpus='independentPublic',family=family,faceCount=q['faceCount'],wholeProof='EXP1875',checkedMethods=methods)
    assert key(o) not in oldkey
    oldkey.add(key(o));more.append(o)
solids=[*old['solids'],*more]
summary=dict(old['solidSummary'])
summary.update(bodies=len(solids),files=len({q['fileSHA256'] for q in solids}),
               bodiesByCorpus=dict(Counter(q['corpus'] for q in solids)),
               saveCodes=sorted({q['saveCode'] for q in solids}),
               knownSourceBodyIndices=sum('index' in q['nativeBody'] for q in solids),
               familyCounts=[[*k,c] for k,c in sorted(Counter((q['family'],q['corpus'],q['wholeProof']) for q in solids).items())])
assert len(more)==2 and len(refused)==3 and summary['bodies']==116 and summary['files']==114
assert len(summary['saveCodes'])==19
print(json.dumps(dict(inputs={'EXP1769/inventory.json':oldsha,'EXP1875/proof.json':newsha,'EXP1875/manifest.json':mansha},
    solids=solids,sheets=old['sheets'],solidSummary=summary,sheetSummary=old['sheetSummary'],
    additionalSourceCases=more,unadmittedPublicCases=refused),
    sort_keys=True,separators=(',',':')))
