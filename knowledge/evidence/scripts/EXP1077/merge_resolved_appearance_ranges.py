"""Map the checked feature-stream appearance copies."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked, merge, plan, read, write
spec = spec_from_file_location('prior',B/'EXP1076'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
out,path = map(Path,sys.argv[1:])
W = defaultdict(set)
for r in json.loads(path.read_text())['rows']:
    if not r['copies']:
        continue
    key = (r['file'][:8],r['stream'],None)
    q,z,t = r['payload'],r['firstEnd'],r['secondEnd']
    u,v,n,e,i,j,x,y,_,p,l = r['bodyFields']
    known = [(q,q+4,'initialRGB'),(q+12,z,'firstCString'),(z,t,'materialLabel'),
             (u,v,'compactCString'),(n,e,'appearanceName'),(e+1,e+5,'packedRGB'),
             (i,j,'textureString'),(x,y,'detailString'),(p,l,'bodyEndCString')]
    if r['extended']:
        k,m = r['extended']
        known.append((k,m,'extensionCString'))
    known.extend((k,m,'tailCString') for k,m,_ in r['tail'])
    last = q
    for start,stop,tag in sorted(known):
        assert last<=start<stop<=r['end']
        if start>last:
            W[key].add((last,start,'resolvedAppearance.fieldsUnknown',1077,('outside',)))
        W[key].add((start,stop,'resolvedAppearance.'+tag,1077,('outside',)))
        last = stop
    if last<r['end']:
        W[key].add((last,r['end'],'resolvedAppearance.fieldsUnknown',1077,('outside',)))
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
        assert family=='Config-N-ResolvedFeatures'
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
summary = json.loads((B/'EXP1076'/'counts.json').read_text())
total = sum(add.values())
summary.update(newExtractedBytes=total,byLabel=add,refinedByLabel={},conflicts=conflicts,
               deltaSHA256=write(out,sorted(update)))
summary['remainingBytes']['extracted']-=total
summary['remainingResolvedFeatures']-=total
summary['extractedExplicitUnknown']+=sum(n for k,n in add.items() if A.labelled_unknown(k))
print(json.dumps(summary,sort_keys=True,indent=2))
