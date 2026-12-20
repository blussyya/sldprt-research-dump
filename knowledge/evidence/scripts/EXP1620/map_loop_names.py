"""Serialize the validated ResolvedFeatures face-name changes."""
from collections import defaultdict, Counter
import hashlib
import json
import lzma
from pathlib import Path
import sys

prior=Path(sys.argv[1])
proof=json.loads(Path(sys.argv[2]).read_text())
counts=json.loads(prior.read_text())
rows=defaultdict(list)
labels=Counter()
sources=Counter()
for h,i,code,a,z,label,old in proof['ranges']:
    rows[h[:8],i,None].append([a,z,label,1620,old])
    labels[label]+=z-a
    sources[old]+=z-a
assert sources['outside']==proof['outsideBytes']==16
old=sources.copy(); del old['outside']
assert sum(old.values())==proof['refinedUnknownBytes']==76
out=[[*key,sorted(r)]for key,r in sorted(rows.items())]
assert len(out)==2
packed=json.dumps(out,separators=(',',':')).encode()
Path(sys.argv[3]).write_bytes(lzma.compress(packed))
counts['remainingBytes']['extracted']-=16
counts['remainingResolvedFeatures']-=16
counts['extractedExplicitUnknown']-=76
counts.update(affectedStreams=len(out),byLabel=dict(labels),deltaSHA256=hashlib.sha256(packed).hexdigest(),
              proposedExtractedBytes=92,newExtractedBytes=16,newExtractedBytesByFamily={'Config-N-ResolvedFeatures':16},
              newBytesByFamily={'Config-N-ResolvedFeatures':16},extractedExplicitUnknownChange=-76,
              refinedByLabel=dict(old),refinedBytesByFamily={'Config-N-ResolvedFeatures':76},refinedExtractedBytes=76)
Path(sys.argv[4]).write_text(json.dumps(counts,indent=2,sort_keys=True)+'\n')
