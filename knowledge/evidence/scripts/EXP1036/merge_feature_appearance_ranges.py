"""Map independently copied feature appearances and retain the unknown groups."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP200'))
from extend import checked, merge, plan, read, write
spec = spec_from_file_location('prior',B/'EXP1033'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
out,path = map(Path,sys.argv[1:])
W = defaultdict(set)
for f in json.loads(lzma.decompress(path.read_bytes()))['files']:
    key = (f['file'][:8],f['stream'],None)
    for r in f['rows']:
        assert 'Config-N' in r['copies']
        a,q,z,t = r['at'],r['payload'],r['firstEnd'],r['secondEnd']
        u,v,n,e,i,j,x,y,_,p,l = r['bodyFields']
        known = [(a,q,'class'),(q,q+4,'initialRGB'),(q+12,z,'firstCString'),(z,t,'materialLabel'),
                 (u,v,'compactCString'),(n,e,'appearanceName'),(e+1,e+5,'packedRGB'),
                 (i,j,'textureString'),(x,y,'detailString'),(p,l,'bodyEndCString')]
        if r['extended']:
            k,m = r['extended']
            known.append((k,m,'extensionCString'))
        known.extend((k,m,'tailCString') for k,m,_ in r['tail'])
        last = a
        for start,stop,tag in sorted(known):
            assert last<=start<stop<=r['end']
            if start>last:
                W[key].add((last,start,'featureAppearance.fieldsUnknown',1036,('outside',)))
            W[key].add((start,stop,'featureAppearance.'+tag,1036,('outside',)))
            last = stop
        if last<r['end']:
            W[key].add((last,r['end'],'featureAppearance.fieldsUnknown',1036,('outside',)))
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
summary = json.loads((B/'EXP1033'/'counts.json').read_text())
total = sum(add.values())
summary.update(newExtractedBytes=total,byLabel=add,refinedByLabel={},conflicts=conflicts,
               deltaSHA256=write(out,sorted(update)))
summary['remainingBytes']['extracted']-=total
summary['remainingCnfgObjs']-=total
summary['extractedExplicitUnknown']+=sum(n for k,n in add.items() if A.labelled_unknown(k))
print(json.dumps(summary,sort_keys=True,indent=2))
