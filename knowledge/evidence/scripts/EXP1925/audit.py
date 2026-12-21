"""Add the independently replayed half-cylinder to the exact native inventory."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

root=Path(sys.argv[1])
def read(exp,name):
    d=root/f'EXP{exp}'
    entries={p:h for h,p in (l.split(maxsplit=1) for l in (d/'SHA256SUMS').read_text().splitlines())}
    b=(d/name).read_bytes()
    s=sha256(b).hexdigest()
    assert entries[name]==s
    return json.loads(b),s

old,oldsha=read(1876,'inventory.json')
q,qsha=read(1923,'final.json')
assert not any(p['fileSHA256']==q['h'] for p in old['solids']+old['sheets'])
assert q['config']==0 and q['code']==4700 and q['body']==2 and q['nativeMember']==1
assert q['cfg']['selected']==0 and q['cfg']['stamps']==q['cfg']['active']==q['cfg']['ids']==[0]
assert q['cfg']['managerRosterAgrees'] and q['cfg']['stampCompared']
shape=q['analyticDomain']
assert shape['status']=='exact native half-cylinder' and shape['body']==2
assert (shape['faceCount'],shape['edgeCount'],shape['vertexCount'])==(4,6,4)
assert shape['oppositeSemicircleRefused'] and not shape['worldOrOtherPlacementApplied']
assert sorted(c[-2:] for c in shape['caps'])==[[-1,1],[-1,1]] and len(shape['joins'])==2
top=q['top']
assert not top['failures'] and top['typedBodyType']==1 and top['regions']==top['shells']==2
assert top['roles']['twoAttachedFINs']==6 and top['vertexLinks']['interiorCycle']==4
assert q['audit']['counts']=={'direct LINE endpoint:exact':8,'literal PLANE point:exact':8,'literal CYLINDER point:exact':4}
assert old['solidSummary']['bodies']==116
add=dict(fileSHA256=q['h'],config=0,saveCode=4700,nativeBody=dict(index=q['body'],selector='sourceProofBodyIndex'),
         corpus='original',family='half-cylinder',faceCount=4,wholeProof='EXP1923',
         checkedMethods=['EXP1923 literal semicircle and axial generators','EXP1843 raw incidence'])
solids=[*old['solids'],add]
summary=dict(old['solidSummary'])
summary.update(bodies=len(solids),files=len({r['fileSHA256'] for r in solids}),
               bodiesByCorpus=dict(Counter(r['corpus'] for r in solids)),
               saveCodes=sorted({r['saveCode'] for r in solids}),
               knownSourceBodyIndices=sum('index' in r['nativeBody'] for r in solids),
               familyCounts=[[*k,n] for k,n in sorted(Counter((r['family'],r['corpus'],r['wholeProof']) for r in solids).items())])
assert summary['bodies']==117 and summary['files']==115 and len(summary['saveCodes'])==19
assert summary['bodiesByCorpus']=={'original':50,'net':65,'independentPublic':2}
result=dict(old,solids=solids,solidSummary=summary,additionalSourceCases=[*old['additionalSourceCases'],add],
            inputs={'EXP1876/inventory.json':oldsha,'EXP1923/final.json':qsha})
print(json.dumps(result,separators=(',',':'),sort_keys=True))
