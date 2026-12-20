"""Map verified stamp copies and counted unknown-role strings."""
from collections import Counter, defaultdict
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

PRIOR,BASE,PROOF,OUT,COUNTS=map(Path,sys.argv[1:])
spec=spec_from_file_location('atlas',PRIOR.with_name('coverage.py'))
P=module_from_spec(spec)
spec.loader.exec_module(P)
low=json.loads(BASE.read_bytes())['residualByFamily']
d=defaultdict(list)
families=Counter()
labels=Counter()
A=P.read(186,'atlas')
for h,i,a,b,key,prior in json.loads(PROOF.read_bytes())['rows']:
    assert prior==[[a,b,'outside']]
    family=A[h][4][i][0]
    assert family in ('Header2','Config-N-ModelHeader')
    label={0:'headerStamp.modelStampsWord0CopyLE32',8:'headerStamp.modelStampsWord8CopyLE32',
           'secondCString':'headerLog.secondCountedCStringUnknownRole'}[key]
    d[h[:8],i,None].append([a,b,label,1469,'outside'])
    families[family]+=b-a
    labels[label]+=b-a
atlas=P.read(186,'ledger')
layers=[{(h,i,j):r for h,i,j,r in P.checked(e,'delta')if (h,i,j) in d}for e in P.ATLAS_DELTAS]
sizes={(h[:8],i,None):n for h,(_,_,_,_,ss) in A.items()for i,(_,n,_)in enumerate(ss)if (h[:8],i,None) in d}
rows=[]
for h,i,p in atlas:
    key=(h,i,None)
    if key not in d:continue
    n=sizes.pop(key)
    for latest in layers:
        patch=latest.pop(key,None)
        if patch:p=P.merge(p,patch,n)
    frag=sorted(d.pop(key))
    assert all([[max(a,x),min(b,y),k]for a,b,k,*_ in p if a<y and b>x]==[[x,y,'outside']]
               for x,y,*_ in frag)
    P.merge(p,frag,n)
    rows.append([*key,frag])
assert not d and not sizes and not any(layers)
n=sum(families.values());unknown=sum(v for k,v in labels.items()if P.labelled_unknown(k))
assert n==4014 and unknown==1198
p=json.dumps(sorted(rows),separators=(',',':')).encode()
OUT.write_bytes(lzma.compress(p))
counts=json.loads(PRIOR.read_bytes())
counts['remainingBytes']['extracted']-=n
counts['extractedExplicitUnknown']+=unknown
for family,k in [('Header2','remainingHeader2'),('Config-N-ModelHeader','remainingConfigModelHeader')]:
    counts[k]=sum(x['extracted'].get(family,0)for x in low.values())-families[family]
counts.update(byLabel=dict(labels),deltaSHA256=hashlib.sha256(p).hexdigest(),
              newBytesByFamily=dict(families),proposedExtractedBytes=n,newExtractedBytes=n,
              affectedStreams=len(rows),extractedExplicitUnknownChange=unknown)
COUNTS.write_text(json.dumps(counts,sort_keys=True,indent=2)+'\n')
