"""Apply new RF fields only inside exactly checked header and Definition gaps."""
from collections import Counter, defaultdict
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

PRIOR,RANGES,OUT,COUNTS=map(Path,sys.argv[1:5])
EXP,N=map(int,sys.argv[5:7])
source=PRIOR.parent
spec=spec_from_file_location('prior_atlas',source/'coverage.py')
P=module_from_spec(spec)
spec.loader.exec_module(P)
wanted=defaultdict(list)
for h,i,a,z,k in json.loads(RANGES.read_text()):
    wanted[h[:8],i,None].append([a,z,k,EXP,'outside'])
ledger={(d,i,None):rows for d,i,rows in P.read(186,'ledger')if (d,i,None)in wanted}
layers=[{(d,i,j):rows for d,i,j,rows in P.checked(e,'delta')if (d,i,j)in wanted}for e in P.ATLAS_DELTAS]
items=[]
labels=Counter()
families=Counter()
for h,(_,_,_,_,streams) in P.read(186,'atlas').items():
    for i,(kind,size,_) in enumerate(streams):
        key=(h[:8],i,None)
        if key not in wanted:
            continue
        assert kind in ('Header2','Config-N-ModelHeader','Definition')
        existing=ledger.pop(key)
        for layer in layers:
            if p:=layer.pop(key,None):
                existing=P.merge(existing,p,size)
        p=sorted(wanted.pop(key))
        P.merge(existing,p,size)
        for a,z,k,_,_ in p:
            labels[k]+=z-a
            families[kind]+=z-a
        items.append([*key,p])
assert not ledger and not wanted and not any(layers)
assert sum(labels.values())==N
packed=json.dumps(sorted(items),separators=(',',':')).encode()
OUT.write_bytes(lzma.compress(packed))
counts=json.loads(PRIOR.read_text())
counts['remainingBytes']['extracted']-=N
assert dict(families)=={'Header2':400,'Config-N-ModelHeader':240,'Definition':2896}
for key,family in [('remainingHeader2','Header2'),('remainingConfigModelHeader','Config-N-ModelHeader'),('remainingDefinition','Definition')]:
    counts[key]-=families[family]
unknown=sum(n for k,n in labels.items()if P.labelled_unknown(k))
counts['extractedExplicitUnknown']+=unknown
counts.update(affectedStreams=len(items),byLabel=dict(labels),deltaSHA256=hashlib.sha256(packed).hexdigest(),
              newBytesByFamily=dict(families),newExtractedBytes=N,
              proposedExtractedBytes=N,extractedExplicitUnknownChange=unknown,preservedBytes=0,
              refinedExtractedBytes=0,preservedByPriorLabel={},refinedByLabel={},labelConflicts=[])
COUNTS.write_text(json.dumps(counts,sort_keys=True,indent=2)+'\n')
