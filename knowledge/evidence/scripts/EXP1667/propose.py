"""Refine coarse expanded wire sections with checked native fields."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import sys

original,net,previous,fast=map(Path,sys.argv[1:])
sys.path[:0]=[str(previous),str(fast)]
import coverage as c
from check_audit_merge import incremental

O=json.loads(original.read_text())
N=json.loads(net.read_text())
A=c.read(186,'atlas')
M={}
keys={}
scopes=[]
for r in O['frames']:
    h=r['file'];i=r['stream']
    code,_,_,_,streams=A[h]
    kind,size,parts=streams[i]
    assert kind=='Config-N-ResolvedFeatures'
    assert code==r['code']
    a,z,n=r['frameAt'],r['frameEnd'],r['innerLength']
    ix=[j for j,p in enumerate(parts) if (p[0],p[1],p[4])==(a,z,n)]
    if not ix:
        scopes.append([h,i,None,a,z,n,0])
        continue
    j,=ix
    k=h[:8],i,j
    assert k not in M
    M[k]=parts[j][-1]
    keys[k]=(n,r)
for ex in c.ATLAS_DELTAS:
    for h,i,j,d in c.checked(ex,'delta'):
        k=h,i,j
        if k in M:M[k]=incremental(M[k],d,keys[k][0])
delta=[]
byLabel=Counter()
old=Counter()
framed_remainder=0
for k,(n,r) in sorted(keys.items()):
    prior=M[k]
    edits=[]
    kept=0
    for a,z,label,kind,node in r['fields']:
        assert 0<=a<z<=n and label.startswith('wireXT.')
        covered=0
        for p,q,l,*_ in prior:
            if q<=a:continue
            if p>=z:break
            x,y=max(a,p),min(z,q)
            covered+=y-x
            if l!='plain':
                old[l]+=y-x
                continue
            edits.append([x,y,label,1667,l])
            byLabel[label]+=y-x
            kept+=y-x
        assert covered==z-a
    if edits:delta.append([*k,edits])
    framed_remainder+=sum(q-p for p,q,l,*_ in prior if l=='plain')-kept
    scopes.append([k[0],k[1],k[2],r['frameAt'],r['frameEnd'],n,kept])
assert len(O['frames'])==16 and len(N['frames'])==5
print(json.dumps(dict(original=O,net=N,frames=sorted(scopes),byLabel=byLabel,priorOtherLabels=old,
                      remainingPlainBytesInScope=framed_remainder,delta=delta),
                 sort_keys=True,separators=(',',':')))
