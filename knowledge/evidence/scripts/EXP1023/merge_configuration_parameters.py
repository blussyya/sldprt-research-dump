"""Map counted parameter lists and the independently checked suppression words."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B/'EXP200'))
from extend import checked, merge, plan, read, write
spec = spec_from_file_location('prior', B/'EXP1021'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
out,evidence = map(Path,sys.argv[1:])
r = json.loads(lzma.decompress(evidence.read_bytes()))
W = {(v['file'][:8],v['stream'],None):v for v in r['rows']}
ledger = {(f,i):v for f,i,v in read(186,'ledger')}
layers = [{(f,i,j):v for f,i,j,v in checked(n,'delta') if j is None} for n in A.ATLAS_DELTAS]
add, refined = Counter(), Counter()
conflicts = defaultdict(Counter)
update = []
explicit = 0
for sha, (_,_,_,_,streams) in read(186,'atlas').items():
    for i, (family,size,_) in enumerate(streams):
        key = (sha[:8],i,None)
        if not (v:=W.pop(key,None)):
            continue
        assert family=='CnfgObjs'
        prior = ledger[sha[:8],i]
        for layer in layers:
            if p:=layer.get(key):
                prior = merge(prior,p,size)
        wanted = set()
        def put(a,z,k,allowed=('outside',)):
            assert 0<=a<z<=size
            wanted.add((a,z,'cnfgObjs.'+k,1023,allowed))
        for p in v['parameters']:
            a,q,z,stop = p['at'],p['nameAt'],p['valueAt'],p['stop']
            c = p['countAt']
            assert stop==z+24
            put(c,c+2,'parameterCount')
            put(a,q,'parameterClass')
            put(q,z,'parameterName')
            put(z,z+8,'parameterMetres' if p.get('matches',{}).get('0') else 'parameterF64UnitsUnknown')
            put(z+8,stop,'parameterTailUnknown')
        states = {p['at'] for p in v['states'] if p['flag']==p['tableFlag']}
        states.update(p['at'] for p in v['native'] if p['flag']==p['nativeFlag']==int(not p['nativeHead']))
        for a in states:
            put(a,a+4,'featureSuppressionWord',('cnfgObjs.objectFlagUnknown',))
        patch = plan(prior,wanted,conflicts)
        for a,z,k,_,old in patch:
            n = z-a
            (add if old=='outside' else refined)[k]+=n
            explicit+=n*(A.labelled_unknown(k)-A.labelled_unknown(old))
        if patch:
            update.append([*key,patch])
assert not W
summary = json.loads((B/'EXP1021'/'counts.json').read_text())
total = sum(add.values())
summary.update(newExtractedBytes=total,byLabel=add,refinedByLabel=refined,
               conflicts=conflicts,deltaSHA256=write(out,sorted(update)))
summary['remainingBytes']['extracted']-=total
summary['remainingCnfgObjs']-=total
summary['extractedExplicitUnknown']+=explicit
print(json.dumps(summary,sort_keys=True,indent=2))
