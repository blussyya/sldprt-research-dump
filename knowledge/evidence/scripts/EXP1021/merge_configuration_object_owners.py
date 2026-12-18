"""Map the checked CnfgObjs fields without assigning unknown body bytes."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B/'EXP200'))
from extend import checked, merge, plan, read, write
spec = spec_from_file_location('prior', B/'EXP1019'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
out,evidence = map(Path,sys.argv[1:])
r = json.loads(lzma.decompress(evidence.read_bytes()))
W = {(v['file'][:8],v['stream'],None):v for v in r['rows']+r['empty']}
ledger = {(f,i):v for f,i,v in read(186,'ledger')}
layers = [{(f,i,j):v for f,i,j,v in checked(n,'delta') if j is None} for n in A.ATLAS_DELTAS]
add = Counter()
conflicts = defaultdict(Counter)
update = []
remain = 0
for sha, (_,_,_,_,streams) in read(186,'atlas').items():
    for i, (family,size,_) in enumerate(streams):
        if family!='CnfgObjs':
            continue
        key = (sha[:8],i,None)
        prior = ledger[sha[:8],i]
        for layer in layers:
            if p:=layer.get(key):
                prior = merge(prior,p,size)
        remain += sum(z-a for a,z,k,*_ in prior if k=='outside')
        if not (v:=W.pop(key,None)):
            continue
        assert size==v['bytes']
        wanted = []
        def put(a,z,k):
            assert 0<=a<z<=size
            wanted.append((a,z,'cnfgObjs.'+k,1021,('outside',)))
        put(0,2,'partObjectCount')
        if 'shape' in v:
            put(2,4,'emptyPrefixUnknown')
            put(4,size,'emptyStringFields')
        else:
            for x in v['owners']:
                if not x['roles']:
                    continue
                a,q = x['at'],x['flagAt']
                put(a,q,'partObjectClass')
                put(q,q+4,'objectFlagUnknown')
                put(q+4,q+8,'keywordFeatureId')
            for x in v['refs']+v['otherTypedRefs']:
                a,q,z = x['at'],x['nameAt'],x['nameEnd']
                put(a,q,'referenceClass')
                put(q,z,'referenceName')
                put(z,z+4,'configurationId' if x['word']==2 else 'unresolvedReferenceWordUnknown')
                put(z+4,z+14,'referenceTrailerUnknown')
        patch = plan(prior,wanted,conflicts)
        for a,z,k,*_ in patch:
            add[k]+=z-a
        if patch:
            update.append([*key,patch])
assert not W
summary = json.loads((B/'EXP1019'/'counts.json').read_text())
total = sum(add.values())
summary.update(newExtractedBytes=total,remainingCnfgObjs=remain-total,byLabel=add,refinedByLabel={},
               conflicts=conflicts,deltaSHA256=write(out,sorted(update)))
summary['remainingBytes']['extracted']-=total
summary['extractedExplicitUnknown']+=sum(v for k,v in add.items() if A.labelled_unknown(k))
print(json.dumps(summary,sort_keys=True,indent=2))
