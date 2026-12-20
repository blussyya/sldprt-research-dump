"""Check the shared-curve slots against the additional generic attribute index."""
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

alias,proof,ranges=map(Path,sys.argv[1:])
proven=json.loads(lzma.decompress(proof.read_bytes()))
frames={(f['h'][:8],f['stream'],f['frame']):f for f in proven['frames']}
assert len(frames)==289
rows={(h,i,j):spans for h,i,j,spans in json.loads(alias.read_text())}
w=set(rows)
assert len(rows)==8 and sum(len(v) for v in rows.values())==43
checked=0
with ranges.open('rb') as f:
    for line in f:
        h,i,j,spans=json.loads(line)
        k=h[:8],i,j
        if k not in rows:
            continue
        p=frames[k]
        assert h==p['h'] and k in w
        assert len(spans)==p['spans'] and sha256(line.rstrip(b'\n')).hexdigest()==p['assignmentDigest']
        for a,z,*_ in rows[k]:
            assert all(y<=a or z<=x for x,y,*_ in spans)
        checked+=len(spans)
        w.remove(k)
assert not w
print(json.dumps(dict(checkedFrames=8,checkedAliasSpans=43,checkedAttributeSpans=checked,overlapBytes=0),
                 sort_keys=True,separators=(',',':')))
