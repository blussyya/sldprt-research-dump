from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

root=Path(sys.argv[1])
def read(exp,name):
    p=root/f'EXP{exp}'
    b=(p/name).read_bytes()
    digest=sha256(b).hexdigest()
    manifest={n:h for h,n in (line.split(maxsplit=1) for line in (p/'SHA256SUMS').read_text().splitlines())}
    assert manifest[name]==digest
    return json.loads(b),digest

prior,p0=read(2080,'inventory.json')
proof,p1=read(2081,'final.json')
assert prior['solidSummary']['bodies']==131 and prior['solidSummary']['files']==129
assert [(r['h'][:8],r['code']) for r in proof]==[('355ac304',4700),('61ea5810',15000),('8c835c79',15000)]
assert all(len({r[key] for r in proof})==3 for key in ('h','stream','expanded'))
finger,={r['whole']['geometryFingerprint'] for r in proof}
assert len(bytes.fromhex(finger))==32
p0ref=proof[0]
ref,=[r for r in prior['solids'] if r['fileSHA256']==p0ref['h']]
assert ref['config']==0 and ref['faceCount']==7 and ref['wholeProof']=='EXP2078'
assert ref['sourceStreamSHA256']==p0ref['stream'] and ref['expandedSourceSHA256']==p0ref['expanded']
for rows in (prior['solids'],prior['additionalSourceCases']):
    a,=[r for r in rows if r['fileSHA256']==p0ref['h']]
    a['correlatedGeometrySignature']=finger
new=[]
for row in proof[1:]:
    assert row['config']==0 and row['body']==2
    sel=row['selection']
    assert sel['why']=='flag' and sel['ids']==sel['active']==[0] and sel['selected']==0
    assert sel['stampCompared'] and sel['managerRosterAgrees'] and sel['headerCount']==sel['managerCount']==1
    assert row['h'] not in {r['fileSHA256'] for r in prior['solids']+prior['sheets']}
    assert len(bytes.fromhex(row['stream']))==len(bytes.fromhex(row['expanded']))==32
    assert row['stream'] not in {r.get('sourceStreamSHA256') for r in prior['solids']}
    assert row['expanded'] not in {r.get('expandedSourceSHA256') for r in prior['solids']}
    t=row['top'];g=row['whole']
    assert (t['typedBodyType'],t['regions'],t['shells'],t['edges'],t['vertices'])==(1,2,2,15,10)
    assert t['rosters']['bodyShells']==[1,'incompleteRoster']
    assert t['roles']=={'loopLength4':5,'faceLoopCount1':7,'loopLength5':2,'twoAttachedFINs':15}
    assert t['failures']=={} and g['twoShellFaceIncidence'] and g['solidBoundaryComplete']
    assert g['orderedQuarterControls']==2 and g['oppositeOrientationExcluded'] and g['axialGeneratorCount']==5
    assert len(g['caps'])==2 and len(g['sideWalls'])==5
    new.append(dict(fileSHA256=row['h'],config=row['config'],saveCode=row['code'],
                    nativeBody=dict(index=row['body'],selector='sourceProofBodyIndex'),
                    corpus='original',family='square prism with one finite quarter-rounded corner',
                    faceCount=7,wholeProof='EXP2081',sourceStreamSHA256=row['stream'],
                    expandedSourceSHA256=row['expanded'],correlatedGeometrySignature=finger,
                    checkedMethods=['EXP2081 literal finite cap arcs, wall carriers and saved REGION routes']))
solids=prior['solids']+new
summary=dict(prior['solidSummary'],bodies=len(solids),files=len({x['fileSHA256'] for x in solids}),
             bodiesByCorpus=dict(Counter(x['corpus'] for x in solids)),saveCodes=sorted({x['saveCode'] for x in solids}),
             knownSourceBodyIndices=sum('index' in x['nativeBody'] for x in solids),
             familyCounts=[[*k,n] for k,n in sorted(Counter((x['family'],x['corpus'],x['wholeProof']) for x in solids).items())])
assert summary['bodies']==133 and summary['files']==131 and len(summary['saveCodes'])==19
assert summary['bodiesByCorpus']=={'independentPublic':2,'net':74,'original':57} and len(prior['sheets'])==15
out=dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=prior['additionalSourceCases']+new,
         inputs={'EXP2080/inventory.json':p0,'EXP2081/final.json':p1})
print(json.dumps(out,sort_keys=True,separators=(',',':')))
