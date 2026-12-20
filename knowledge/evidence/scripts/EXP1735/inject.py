"""Join exact E1718 face witnesses and E1731 auxiliary witnesses."""
from hashlib import sha256
import json
from pathlib import Path
import sys

base, ext, evidence, faces, aux = map(Path, sys.argv[1:])
a = faces.read_bytes()
assert sha256(a).hexdigest() == (evidence/'EXP1718/range-cache.sha256').read_text().strip()
scopes = {}
for line in a.splitlines():
    h,i,j,rows=json.loads(line)
    k=f'{h[:8]}:{i}:{j}'
    assert k not in scopes
    scopes[k] = [[x,z] for x,z,role in rows if role.endswith('FACE.surface.typedSurfaceWithDirectBacklink')]
assert sum(map(len,scopes.values())) == 13235
b = aux.read_bytes()
assert sha256(b).hexdigest() == (evidence/'EXP1731/delta.sha256').read_text().strip()
rings = {f'{h}:{i}:{j}':[[x,z,role.split('.')[1]] for x,z,role,_,_ in rows] for h,i,j,rows in json.loads(b)}
assert sum(map(len,rings.values())) == 12576
source = base.read_text()
anchor = 'function inspect(bytes,g,r){'
end = 'const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
result = 'assignmentDigest,notes,excluded,refused};'
assert all(source.count(x) == 1 for x in (anchor,end,result))
prefix = 'const directFaceScopes='+json.dumps(scopes,separators=(',',':'))+';\nconst surfaceAuxScopes='+json.dumps(rings,separators=(',',':'))+';\n'
sys.stdout.write(source.replace(anchor,prefix+anchor).replace(end,ext.read_text()+end).replace(
    result,'assignmentDigest,notes,excluded,refused,vertexRoles,vertexReject,vertexCounts,vertexControls};'))
