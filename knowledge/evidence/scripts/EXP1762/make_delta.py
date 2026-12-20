"""Keep only declared, checked SP_CURVE slot intervals and redacted roles."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

scripts, report, dest=map(Path,sys.argv[1:])
raw=json.loads(report.read_bytes())
prior=json.loads(lzma.decompress((scripts/'EXP1691/proof.json.xz').read_bytes()))
rows=[];delta=[];by=Counter();counts=Counter();controls=Counter()
for q in raw['frames']:
    v=q.pop('spRoles')
    rejected=q.pop('spReject')
    counts.update(q.pop('spCounts'));controls.update(q.pop('spControls'))
    h,i,j=q['h'],q['stream'],q['frame']
    selected=[]
    for a,z,k in v:
        assert 0<=a<z<=q['bytes'] and z-a in (2,4) and k.startswith('localSP_CURVE.')
        by[k]+=z-a
        selected.append([a,z,k,1762,'plain'])
    assert all(x[1]<=y[0] for x,y in zip(selected,selected[1:]))
    if selected:
        delta.append([h[:8],i,j,selected])
    rows.append({'h':h,'stream':i,'frame':j,'expandedDigest':q['expandedDigest'],
                 'streamDigest':q['streamDigest'],'spans':len(selected),
                 'bytes':sum(z-a for a,z,*_ in selected),
                 'roleDigest':sha256(json.dumps(selected,separators=(',',':')).encode()).hexdigest(),
                 'rejected':rejected})
assert raw==prior and len(rows)==289 and counts['spCurveRecords']==2462
stored=(json.dumps(delta,separators=(',',':'))+'\n').encode()
dest.write_bytes(stored)
print(json.dumps({'frames':rows,'deltaSHA256':sha256(stored).hexdigest(),
                  'framesChanged':len(delta),'spans':sum(x['spans'] for x in rows),
                  'bytes':sum(by.values()),'counts':counts,'controls':controls,'bytesByRole':by},
                 sort_keys=True,separators=(',',':')))
