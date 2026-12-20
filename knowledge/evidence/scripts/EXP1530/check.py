"""Test the three SWIFT manager trailer words against independently typed fields."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
S=Path(sys.argv[1])
sys.path[:0]=[str(S/'EXP191'),str(S/'EXP170')]
from manager import manager,headers
from names import candidates
W={}
for f in sys.argv[2:4]:
    for r in json.load(open(f))['rows']:W[r['h']]=r
membership={x['h']:x for x in json.load(open(sys.argv[4]))['rows']}
C=Counter();rows=[];fixed=Counter()
def u(b,p):return struct.unpack_from('<I',b,p)[0]
for ln in sys.stdin:
    h,c,r=json.loads(ln)
    if h not in W:continue
    q=W.pop(h); i=q['config']
    s=next(base64.b64decode(v)for j,k,v in r if j==q['s'] and k.startswith('SWIFT/'))
    m=next(base64.b64decode(v)for j,k,v in r if k.split('/')[-1]=='CMgr')
    b=next(base64.b64decode(v)for j,k,v in r if k.split('/')[-1]=='CMgrHdr2')
    assert hashlib.sha256(s).hexdigest()==q['digest'] and hashlib.sha256(m).hexdigest()==q['managerDigest']
    _,la,sa,z=q['scope'][0];n0,n1=q['name'];assert m[sa:z]==s[n0:n1]
    before=[x for x in manager(m) if x[0]<la][-1]
    hh,=[x for x in headers(b,c)[0] if x[4]==i]
    assert before[3]==i and before[4]==hh[6]
    words=struct.unpack_from('<III',m,z)
    assert words[:2]==(1,1)
    A=words[2]; key=membership.get(h,{})
    checks={
        'streamByteLength':len(s),'schemaSerial':q['schema'],'numericConfiguration':i,'release':c,
        'managerConfigurationCount':len(manager(m)),
        'managerWord0':before[5],'managerWord1':before[6],
        'headerStamp':hh[5],'headerFlag':hh[3],'headerWord1':hh[-2],'headerWord2':hh[-1],
        'literalClassCount':len(re.findall(b'\xff\xff\x01\x00',s)),
        'schemaNode16':u(s,n1+24)>>16,
    }
    for k in ('faces','bodies','edges','vertices'):
        if key.get('native'):checks['native'+k]=key['native'][k]
    if q['folder']:
        a,z0,_,end=q['folder']
        node=next((j for t,z1,j,k in candidates(s,0x8003) if t==z0),None)
        if node is not None:checks['detailFolderFeatureId']=node
    # A repeated fixed offset tests a structural alternative, not ownership.
    for o in range(-8,30):
        if n1+o>=0 and n1+o+4<=len(s) and u(s,n1+o)==A:
            fixed[o]+=1
    sh=[d for d in (-4,-2,2,4) if struct.unpack_from('<III',m,z+d)==words]
    matches=[k for k,v in sorted(checks.items()) if v==A]
    for k in checks:C[k+'Tested']+=1
    for k in matches:C[k+'Matches']+=1
    C['bothOne']+=1
    C['bothSchemaDefaultOne']+=u(s,n1)==u(s,n1+8)==1
    C['shiftedExactTriple']+=len(sh)
    rows.append([h,c,i,q['schema'],z,words,matches,sh])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows),fixedNoRoleOffsets=fixed),sort_keys=True,separators=(',',':')))

