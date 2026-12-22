from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

args=list(map(Path,sys.argv[1:]))
assert len(args) in (1,5)
files=([args[0]/f'EXP{n}/proof.json' for n in (2413,2423,2424,2425,2426)] if len(args)==1 else args)
seed,same,diff,peer_plane,peer_cylinder=[json.loads(p.read_bytes()) for p in files]
key=lambda x:(x['h'],x['edge'])
R={key(x):x for x in seed['rows']}
A={key(x):x for x in same['cases']}
B={key(x):x for x in diff['rows']}
P={key(x):x for x in peer_plane['rows']}
Y={key(x):x for x in peer_cylinder['rows']}
assert len(A)==66 and len(B)==101 and len(R)==167
assert not (set(A)&set(B)) and set(A)|set(B)==set(R)
assert len(P)==len(Y)==11 and set(P)==set(Y)
out=[];counts={k:Counter() for k in ('raw','geometric')}
for k,base in sorted(R.items()):
    q=dict(h=k[0],edge=k[1],cfg=base['config'],code=base['code'],frame=base['frame'],ellipse=base['ellipse'])
    if k in A:
        a=A[k]
        assert base['sameRawAffinePlane'] and a['frame']==q['frame'] and a['ellipse']==q['ellipse']
        for m in counts:
            q[m]=a[m]
    else:
        b=B[k]
        assert not base['sameRawAffinePlane'] and (b['frame'],b['cfg'],b['stream'],b['ellipse'])==(
            q['frame'],q['cfg'],base['stream'],q['ellipse'])
        for m in counts:
            if b[m]=='at least one off-plane cell':
                q[m]='ellipse plane excludes endpoint cell'
            elif b[m]=='at least one equation exclusion':
                q[m]='ellipse equation excludes endpoint cell'
            else:
                assert b[m]=='endpoints compatible'
                p,y=P[k],Y[k]
                assert (p['digest'],p['cfg'],p['stream'],p['ellipse'])==(
                    q['frame'],q['cfg'],base['stream'],q['ellipse'])
                assert (y['frame'],y['cfg'],y['stream'],y['ellipse'])==(
                    q['frame'],q['cfg'],base['stream'],q['ellipse'])
                assert m in p['models'] and m in y['models']
                z=lambda r:{(x['fin'],x['face'],x['support'],x['kind']) for x in r['peers']}
                assert z(p)==z(y)
                if any(x.get('modelResults',{}).get(m,{}).get('contacts')==0 for x in p['peers']):
                    q[m]='actual peer plane has no carrier contacts'
                elif any(x.get('literalUnitCylinderAxis') and x.get('models',{}).get(m,{}).get('status')=='no open arc'
                         for x in y['peers']):
                    q[m]='literal unit-axis cylinder has no common arc'
                else:
                    raise AssertionError((k,m))
    for m in counts:
        counts[m][q[m]]+=1
    out.append(q)
assert all(sum(v.values())==167 for v in counts.values())
assert counts['geometric']['stated geometric nonunit cylinder has no common arc']==1
assert counts['raw']['stated geometric nonunit cylinder has no common arc']==0
print(json.dumps(dict(counts=counts,rows=out,inputs=[sha256(p.read_bytes()).hexdigest() for p in files]),sort_keys=True,separators=(',',':')))
