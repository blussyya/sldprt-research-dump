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

prior,p0=read(2026,'inventory.json')
proof,p1=read(2078,'proof.json')
assert prior['solidSummary']['bodies']==130 and prior['solidSummary']['files']==128
row,=proof
assert row['h'].startswith('355ac304') and row['code']==4700 and row['config']==0 and row['body']==2
assert row['h'] not in {r['fileSHA256'] for r in prior['solids']+prior['sheets']}
assert len(bytes.fromhex(row['stream']))==len(bytes.fromhex(row['expanded']))==32
assert row['stream'] not in {r.get('sourceStreamSHA256') for r in prior['solids']}
assert row['expanded'] not in {r.get('expandedSourceSHA256') for r in prior['solids']}
t=row['top'];g=row['whole']
assert (t['typedBodyType'],t['regions'],t['shells'],t['edges'],t['vertices'])==(1,2,2,15,10)
assert t['rosters']['bodyShells']==[1,'incompleteRoster']
assert t['regionShells']==[[10,1,[1,None]],[36,1,[1,None]]]
assert t['roles']=={'loopLength4':5,'faceLoopCount1':7,'loopLength5':2,'twoAttachedFINs':15}
assert t['failures']=={} and g['twoShellFaceIncidence'] and g['solidBoundaryComplete']
assert g['orderedQuarterControls']==2 and g['oppositeOrientationExcluded'] and g['axialGeneratorCount']==5
assert {c['face'] for c in g['caps']}=={83,123}
assert {f['face'] for f in g['sideWalls']}=={35,37,95,102,126}
case=dict(fileSHA256=row['h'],config=row['config'],saveCode=row['code'],
          nativeBody=dict(index=row['body'],selector='sourceProofBodyIndex'),
          corpus='original',family='square prism with one finite quarter-rounded corner',
          faceCount=7,wholeProof='EXP2078',sourceStreamSHA256=row['stream'],
          expandedSourceSHA256=row['expanded'],
          checkedMethods=['EXP2078 literal two cap loops, ordered quarter arcs, outward walls and both REGION shell routes'])
solids=prior['solids']+[case]
summary=dict(prior['solidSummary'],bodies=len(solids),files=len({x['fileSHA256'] for x in solids}),
             bodiesByCorpus=dict(Counter(x['corpus'] for x in solids)),saveCodes=sorted({x['saveCode'] for x in solids}),
             knownSourceBodyIndices=sum('index' in x['nativeBody'] for x in solids),
             familyCounts=[[*k,n] for k,n in sorted(Counter((x['family'],x['corpus'],x['wholeProof']) for x in solids).items())])
assert summary['bodies']==131 and summary['files']==129 and len(summary['saveCodes'])==19
assert summary['bodiesByCorpus']=={'independentPublic':2,'net':74,'original':55} and len(prior['sheets'])==15
out=dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=prior['additionalSourceCases']+[case],
         inputs={'EXP2026/inventory.json':p0,'EXP2078/proof.json':p1})
print(json.dumps(out,sort_keys=True,separators=(',',':')))
