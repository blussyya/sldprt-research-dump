"""Add the B_CURVE head census to the published raw frame verifier."""
from hashlib import sha256
from pathlib import Path
import json
import sys

base,addon,evidence,*prior=map(Path,sys.argv[1:])
marks={}
for n,path in zip((1719,1725,1742,1759,1762),prior,strict=True):
    b=path.read_bytes()
    assert sha256(b).hexdigest()==(evidence/f'EXP{n}/delta.sha256').read_text().strip()
    for h,i,j,rows in json.loads(b):
        k=f'{h[:8]}:{i}:{j}'
        for a,z,role,number,previous in rows:
            assert number==n and previous=='plain'
            if n==1719 and not role.startswith('localB_CURVE.'):
                continue
            if n==1742 and not role.startswith(('localB_CURVE.','localTRIMMED_CURVE.')):
                continue
            if n==1762 and not role.startswith('localSP_CURVE.b_curve.'):
                continue
            marks.setdefault(k,[]).append([a,z,role,n])
source=base.read_text()
a='function inspect(bytes,g,r){'
b='const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
c='assignmentDigest,notes,excluded,refused};'
assert all(source.count(k)==1 for k in [a,b,c])
prefix='const bcPrior='+json.dumps(marks,separators=(',',':'))+';\n'
sys.stdout.write(source.replace(a,prefix+a).replace(b,addon.read_text()+b)
                 .replace(c,'assignmentDigest,notes,excluded,refused,bcRoles,bcCounts,bcControls};'))
