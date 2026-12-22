from pathlib import Path
from collections import Counter
import json,sys

load=lambda p:json.loads(Path(p).read_bytes())
A,B,P=map(load,sys.argv[1:4])
X={(h,cfg,x['id']):(code,x) for h,code,cfg,x in A['rows']}
F={(h,v):e for h,c,v,e,_,_ in A['frames']}
repeats=set()
for a in P:
    k=a['h'],a['cfg'],a['surface']
    code,d=X[k]
    assert F[k[:2]]==a['expanded'] and code==a['code'] and d['type']==a['supportType']
    diag=a['diagnostic']; expected=diag['faceSurfaceChain']
    assert d['fate']['class']=='head-returning ring' and expected['termination']=='head-returning'
    assert d['fate']['ordered']==expected['ordered'] and d['faces']==diag['allIncomingFACEUses']
    assert d['owner'][0]==diag['declaredOwner']['id'] and d['sameBody']
    assert diag['consumer']['id'] in d['fate']['ordered'] and diag['actualPeer']['id'] not in d['faces']
    repeats.add(k)
assert len(repeats)==7 and len(P)==11
out=[]
for p in (A,B):
    ids={a[0] for a in p['rows']}
    bytype=Counter(r[3]['type'] for r in p['rows'])
    modes=p['counts']; slots=sum(len(r[3]['faces']) for r in p['rows'])
    assert all(r[3]['sameBody'] and r[3]['fate']['class']=='head-returning ring' for r in p['rows'])
    assert modes['multi-use typed surface']==modes['head-returning ring']==len(p['rows'])
    assert modes['FACE records']==modes['checked FACE.surface link']==slots+modes['single-use typed surface']
    out.append([p['mode'],len(ids),len({r[1] for r in p['rows']}),slots,max(len(r[3]['faces']) for r in p['rows']),bytype])
print(json.dumps(dict(recheckedUses=len(P),recheckedCarriers=len(repeats),scopes=out),sort_keys=True,separators=(',',':')))
