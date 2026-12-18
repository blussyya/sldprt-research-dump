"""Map the checked object slots and next-group counts in CnfgObjs."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked, merge, plan, read, write
spec = spec_from_file_location('prior',B/'EXP1030'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
out,path = map(Path,sys.argv[1:])
O = json.loads(lzma.decompress(path.read_bytes()))['rows']
W = defaultdict(set)
for r in O:
    key = (r['file'][:8],r['stream'],None)
    for q in r['references']:
        a = q['at']
        for x,y,k in ((a,a+2,'objectSlot'),(a+2,a+12,'middleUnknown'),(a+12,a+14,'targetKind')):
            W[key].add((x,y,'configObjectRef.'+k,1033,('outside',)))
    for q in r['objectCounts']:
        a = q['at']
        assert q['nextStart']==a+2
        W[key].add((a,a+2,'configObjectRef.nextGroupCount',1033,('outside',)))
ledger = {(f,i):v for f,i,v in read(186,'ledger')}
layers = [{(f,i,j):v for f,i,j,v in checked(n,'delta') if j is None} for n in A.ATLAS_DELTAS]
add = Counter()
conflicts = defaultdict(Counter)
update = []
for sha, (_,_,_,_,streams) in read(186,'atlas').items():
    for i,(family,size,_) in enumerate(streams):
        key = (sha[:8],i,None)
        if not (v:=W.pop(key,None)):
            continue
        assert family=='CnfgObjs'
        prior = ledger[sha[:8],i]
        for layer in layers:
            if p:=layer.get(key):
                prior = merge(prior,p,size)
        patch = plan(prior,v,conflicts)
        for a,z,k,*_ in patch:
            add[k]+=z-a
        if patch:
            update.append([*key,patch])
assert not W
summary = json.loads((B/'EXP1030'/'counts.json').read_text())
total = sum(add.values())
summary.update(newExtractedBytes=total,byLabel=add,refinedByLabel={},conflicts=conflicts,
               deltaSHA256=write(out,sorted(update)))
summary['remainingBytes']['extracted']-=total
summary['remainingCnfgObjs']-=total
summary['extractedExplicitUnknown']+=sum(n for k,n in add.items() if A.labelled_unknown(k))
print(json.dumps(summary,sort_keys=True,indent=2))
