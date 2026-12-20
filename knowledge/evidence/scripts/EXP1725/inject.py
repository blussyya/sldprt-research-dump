"""Replay exact shared-geometry rings at the two proven curve head sets."""
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

base, extension, evidence, line, mixed = map(Path, sys.argv[1:])
source = base.read_text()
anchor = 'function inspect(bytes,g,r){'
end = 'const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
result = 'assignmentDigest,notes,excluded,refused};'
assert all(source.count(x) == 1 for x in (anchor, end, result))
heads = {}
for n, path in [(1714, line), (1719, mixed)]:
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == (evidence/f'EXP{n}/delta.sha256').read_text().strip()
    count = 0
    for h, i, j, fields in json.loads(raw):
        found = [[a,z,k,n] for a,z,k,p,q in fields if k.endswith('.geometric_owner.checkedSharedGeometryRingHead')]
        assert all(x[-2:] == [n, 'plain'] for x in fields)
        if found:
            heads.setdefault(f'{h}:{i}:{j}',[]).extend(found)
            count += len(found)
    assert count == {1714:2217,1719:4170}[n]
withheld = {}
proven = json.loads(lzma.decompress((evidence/'EXP1719/proof.json.xz').read_bytes()))
for h,i,j,*body in proven['frames']:
    for node, why, *_ in body[-1]:
        if why == 'missingTypedBacklink':
            withheld.setdefault(f'{h[:8]}:{i}:{j}',[]).append(node)
assert sum(map(len,withheld.values())) == 5
prefix = 'const ringHeads='+json.dumps(heads,separators=(',',':'))+';\nconst priorWithheld='+json.dumps(withheld,separators=(',',':'))+';\n'
sys.stdout.write(source.replace(anchor,prefix+anchor).replace(end,extension.read_text()+end).replace(
    result,'assignmentDigest,notes,excluded,refused,vertexRoles,vertexReject,vertexCounts,vertexControls};'))
