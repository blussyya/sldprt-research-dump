"""Add the second save while retaining its known geometry correlation."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

root=Path(sys.argv[1])
def get(exp,name):
    d=root/f'EXP{exp}'
    expected={f:h for h,f in (l.split(maxsplit=1) for l in (d/'SHA256SUMS').read_text().splitlines())}
    b=(d/name).read_bytes()
    h=sha256(b).hexdigest()
    assert expected[name]==h
    return json.loads(b),h

old,oldsha=get(1925,'inventory.json')
check,srcsha=get(1926,'final.json')
new,oldCase=check['eligible']
assert [r['code'] for r in (new,oldCase)]==[15000,4700]
assert new['group']==oldCase['group']=='original'
assert all(r['config']==0 and r['body']==2 and r['selectedBy']=='flag' for r in (new,oldCase))
assert new['proof']==oldCase['proof'] and new['proof']['status']=='exact native half-cylinder'
assert new['primarySubsetSignature']==oldCase['primarySubsetSignature']
assert all(new[k]!=oldCase[k] for k in ('h','stream','expanded'))
prior=[r for r in old['solids'] if r['fileSHA256']==oldCase['h']]
assert len(prior)==1 and prior[0]['wholeProof']=='EXP1923'
assert not any(r['fileSHA256']==new['h'] for r in old['solids']+old['sheets'])
assert check['scope']['net']['replayedSoleSelectedSolid']==968 and check['scope']['net']['certified']==0
add=dict(fileSHA256=new['h'],config=0,saveCode=15000,nativeBody=dict(index=2,selector='sourceProofBodyIndex'),
    corpus='original',family='half-cylinder',faceCount=4,wholeProof='EXP1926',
    checkedMethods=['EXP1923 literal semicircle and axial generators','EXP1926 independent active metadata and source words'],
    correlatedWithSource=oldCase['h'],signedBoundarySHA256=new['primarySubsetSignature'])
solids=[*old['solids'],add]
summary=dict(old['solidSummary'])
summary.update(bodies=len(solids),files=len({r['fileSHA256'] for r in solids}),
               bodiesByCorpus=dict(Counter(r['corpus'] for r in solids)),
               saveCodes=sorted({r['saveCode'] for r in solids}),
               knownSourceBodyIndices=sum('index' in r['nativeBody'] for r in solids),
               familyCounts=[[*k,n] for k,n in sorted(Counter((r['family'],r['corpus'],r['wholeProof']) for r in solids).items())])
assert old['solidSummary']['bodies']==117 and summary['bodies']==118 and summary['files']==116
assert len(summary['saveCodes'])==19 and summary['bodiesByCorpus']=={'original':51,'net':65,'independentPublic':2}
result=dict(old,solids=solids,solidSummary=summary,additionalSourceCases=[*old['additionalSourceCases'],add],
            inputs={'EXP1925/inventory.json':oldsha,'EXP1926/final.json':srcsha},
            boundedCorrelatedFamilies=[dict(family='half-cylinder',sourceFiles=[oldCase['h'],new['h']],
            saveCodes=[4700,15000],checkedDistinctBoundaryGeometries=1,projection=new['primarySubsetSignature'])])
print(json.dumps(result,separators=(',',':'),sort_keys=True))
