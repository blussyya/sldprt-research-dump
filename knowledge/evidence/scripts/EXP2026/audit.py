from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

s = Path(sys.argv[1])

def read(exp, name):
    d = s / f'EXP{exp}'
    b = (d / name).read_bytes()
    digest = sha256(b).hexdigest()
    manifest = {n:h for h,n in (line.split(maxsplit=1) for line in (d/'SHA256SUMS').read_text().splitlines())}
    assert manifest[name] == digest
    return json.loads(b), digest

prior, prior_hash = read(2006, 'inventory.json')
proof, proof_hash = read(2025, 'proof.json')
assert prior['solidSummary']['bodies'] == 127 and prior['solidSummary']['files'] == 125
assert [(r['h'][:8], r['code']) for r in proof] == [('093c8411',4700),('6c0a13ca',15000),('e241ae11',4700)]
assert len({r['literal']['geometrySignature'] for r in proof}) == 1
assert all(len({r[f] for r in proof})==3 for f in ('h','stream','expanded'))
previous_files = {x['fileSHA256'] for x in prior['solids'] + prior['sheets']}
new = []
for r in proof:
    assert r['h'] not in previous_files
    assert r['config']['selected']==0 and r['config']['active']==r['config']['ids']==[0]
    assert r['config']['stampCompared'] and r['config']['managerRosterAgrees']
    assert r['body'] == 2 and r['member'] == 1
    assert r['raw']['faces']==[35,44] and r['raw']['supports']==[7,37]
    assert r['raw']['loops']==[41,42,46] and r['raw']['fins']==[40,45,39]
    assert (r['raw']['point'],r['raw']['vertex'],r['raw']['edge'],r['raw']['curve'])==(9,12,11,8)
    assert r['literal']['read']['links']==100 and r['literal']['capUse']==1 and r['literal']['coneUse']==-1
    assert not r['literal']['pairNormSquaredExactlyOne']
    assert all(r['literal'][k] for k in ('capRadiusExact','pointApexExact','nonzeroAxialInterval','baseAtReference',
                                        'reverseSlopeRejectsApex','reversedWindingsRejected'))
    new.append(dict(fileSHA256=r['h'],config=0,saveCode=r['code'],nativeBody=dict(index=2,selector='sourceProofBodyIndex'),
                    corpus='original',family='capped cone with isolated apex FIN',faceCount=2,wholeProof='EXP2025',
                    sourceStreamSHA256=r['stream'],expandedSourceSHA256=r['expanded'],
                    correlatedGeometrySignature=r['literal']['geometrySignature'],
                    checkedMethods=['EXP2025 exact apex and rim, signed slope and complete oriented incidence']))
solids = prior['solids'] + new
summary = dict(prior['solidSummary'],bodies=len(solids),files=len({r['fileSHA256'] for r in solids}),
               bodiesByCorpus=dict(Counter(r['corpus'] for r in solids)),saveCodes=sorted({r['saveCode'] for r in solids}),
               knownSourceBodyIndices=sum('index' in r['nativeBody'] for r in solids),
               familyCounts=[[*k,n] for k,n in sorted(Counter((r['family'],r['corpus'],r['wholeProof']) for r in solids).items())])
assert summary['bodies']==130 and summary['files']==128 and len(summary['saveCodes'])==19
assert summary['bodiesByCorpus']=={'independentPublic':2,'net':74,'original':54} and len(prior['sheets'])==15
out = dict(prior,solids=solids,solidSummary=summary,additionalSourceCases=prior['additionalSourceCases']+new,
           inputs={'EXP2006/inventory.json':prior_hash,'EXP2025/proof.json':proof_hash})
print(json.dumps(out,sort_keys=True,separators=(',',':')))
