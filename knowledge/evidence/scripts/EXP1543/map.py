"""Apply a checked range in the expanded VisualStates section only."""
from collections import Counter
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import hashlib
import json
import lzma
import sys

PRIOR,PROOF,OUT,COUNTS=map(Path,sys.argv[1:])
spec=spec_from_file_location('prior',PRIOR.with_name('coverage.py'))
P=module_from_spec(spec);spec.loader.exec_module(P)
a=json.loads(PROOF.read_text())['proposed']
h,i,j=a[0][:3];k=(h[:8],i,j)
stream=P.read(186,'atlas')[h][4][i]
assert stream[0]=='VisualStates__ZLB'
part=stream[2][j];n=part[4];old=part[-1]
for x in P.ATLAS_DELTAS:
    for d,r,s,rows in P.checked(x,'delta'):
        if (d,r,s)==k:old=P.merge(old,rows,n)
r=[[a,z,l,1543,'outside']for x,y,w,a,z,l in a]
P.merge(old,r,n)
counts=Counter()
for a,z,l,_,_ in r:counts[l]+=z-a
known=sum(n for l,n in counts.items()if not P.labelled_unknown(l))
unknown=sum(counts.values())-known
assert (known,unknown)==(8,10)
packed=json.dumps([[*k,r]],separators=(',',':')).encode()
OUT.write_bytes(lzma.compress(packed))
c=json.loads(PRIOR.read_text())
c['remainingBytes']['expanded']-=known+unknown
c['remainingExpandedVisualStates']-=known+unknown
c['expandedExplicitUnknown']+=unknown
c.update(newExpandedBytes=known+unknown,newExpandedBytesByFamily={stream[0]:known+unknown},
         byLabel=dict(counts),affectedStreams=1,deltaSHA256=hashlib.sha256(packed).hexdigest(),
         newExtractedBytes=0,proposedExtractedBytes=0,refinedExtractedBytes=0,
         newBytesByFamily={},extractedExplicitUnknownChange=0,expandedExplicitUnknownChange=unknown)
COUNTS.write_text(json.dumps(c,sort_keys=True,indent=2)+'\n')
