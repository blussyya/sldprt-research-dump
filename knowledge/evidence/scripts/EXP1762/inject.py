"""Bind SP_CURVE roles to the recorded support, auxiliary and spline indexes."""
import hashlib
import json
from pathlib import Path
import sys

base, ext, evidence, supports, children, curves, rings = map(Path,sys.argv[1:])
checked={}
for id,path in [(1731,supports),(1742,children),(1719,curves),(1725,rings)]:
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==(evidence/f'EXP{id}/delta.sha256').read_text().strip()
    for h,i,j,rows in json.loads(raw):
        k=f'{h}:{i}:{j}'
        pairs=[]
        for a,z,role,code,previous in rows:
            assert (code,previous)==(id,'plain')
            if id in (1725,1731) or id==1742 or role.startswith(('localSP_CURVE.owner.','localTRIMMED_CURVE.owner.')):
                pairs.append([a,z,role])
        checked.setdefault(k,[]).extend(pairs)
s=base.read_text()
a='function inspect(bytes,g,r){'
b='const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
c='assignmentDigest,notes,excluded,refused};'
assert all(s.count(marker)==1 for marker in (a,b,c))
prefix='const oldSpDependencies='+json.dumps(checked,separators=(',',':'))+';\n'
sys.stdout.write(s.replace(a,prefix+a).replace(b,ext.read_text()+b).replace(
    c,'assignmentDigest,notes,excluded,refused,spRoles,spReject,spCounts,spControls};'))
