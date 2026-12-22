from pathlib import Path
from hashlib import sha256
from base64 import b64decode
import json,lzma,sys
sys.path.insert(0,str(Path(sys.argv[1])/'EXP191'))
from manager import headers,manager
r=json.load(sys.stdin)
d={n.lower():b64decode(x) for _,n,x in r.pop('headers')}
H={a[4]:(a[3],a[5],a[6]) for a in headers(d['cmgrhdr2'],r['code'])[0]}
M={a[3]:a[4] for a in manager(d['cmgr'])}
r['rostersAgree']={k:v[2]for k,v in H.items()}==M
r['active']=[k for k,v in H.items()if v[0]]
head=d.get('header2')
r['models']=[[i,H[i][0],H[i][1],len(x) if x else None,sha256(x).hexdigest() if x else None,x==head if x and head else None] for i,*_ in r['rows'] for x in [d.get(f'config-{i}-modelheader')]]
prior=json.load(lzma.open(Path(sys.argv[1])/'EXP2174/proof.json.xz'))
pairs=[q for q in prior if q['h']==r['h'] and q['cfg']==2 and q.get('rawPrimary')]
assert len(pairs)==4 and r['active']==[3] and r['rostersAgree']
R={i:(dg,{b:v for b,ty,v in bs}) for i,_,dg,bs in r['rows']}
for q in pairs:
    a,b=q['ownHead']['hit'][0][1],q['active']['hit'][0][1]
    assert (a,b)==(6,2) and q['rawPrimary']['own'][1]==R[2][0] and q['rawPrimary']['selected'][1]==R[3][0]
    assert all(R[i][1][k][field][0][1]==n for i,k in [(2,a),(3,b)] for field,n in
               [('ATOM_ID_2001',128),('BODY_IN_LIGHTWEIGHT_PERM',1),('LAST_BODY_MODIFYING_FEATURE_ID',241)])
r['crossConfigWitnesses']=[[q['i'],q['a'],q['ownHead']['hit'][0][2],q['active']['hit'][0][2]] for q in pairs]
print(json.dumps(r,separators=(',',':'),sort_keys=True))
