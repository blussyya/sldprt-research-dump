"""Load exact prior carrier-owner and shared-geometry slot witnesses."""
import hashlib
import json
from pathlib import Path
import sys

base, extension, evidence, e1719, e1725 = map(Path, sys.argv[1:])
roles = {}
for number,path in [(1719,e1719),(1725,e1725)]:
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (evidence/f'EXP{number}/delta.sha256').read_text().strip()
    for h,i,j,fields in json.loads(raw):
        kept = []
        for a,z,role,exp,previous in fields:
            assert (exp,previous) == (number,'plain')
            if (number==1719 and any(role.startswith('local'+t+'.owner.') for t in ('TRIMMED_CURVE','B_CURVE'))
                or number==1725 and role.startswith('localGEOMETRIC_OWNER.')):
                kept.append([a,z,role])
        roles.setdefault(f'{h}:{i}:{j}',[]).extend(kept)
source=base.read_text()
anchor='function inspect(bytes,g,r){'
end='const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
result='assignmentDigest,notes,excluded,refused};'
assert all(source.count(x)==1 for x in (anchor,end,result))
prefix='const oldCurveRoles='+json.dumps(roles,separators=(',',':'))+';\n'
sys.stdout.write(source.replace(anchor,prefix+anchor).replace(end,extension.read_text()+end).replace(
    result,'assignmentDigest,notes,excluded,refused,vertexRoles,vertexReject,vertexCounts,vertexControls};'))
