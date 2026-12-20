"""Refine stored ownership-chain fields without replacing earlier labels."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

raw_orig,raw_net,previous,fast,destination=map(Path,sys.argv[1:])
sys.path[:0]=[str(previous),str(fast)]
import coverage as c
from check_audit_merge import incremental

O=json.loads(raw_orig.read_text())
N=json.loads(raw_net.read_text())
A=c.read(186,'atlas')
layer={}
W={}
for r in O['rows']:
    h,i=r['h'],r['i']
    code,_,_,_,streams=A[h]
    kind,_,parts=streams[i]
    assert kind=='Config-N-ResolvedFeatures' and code==r['c']
    a,z,m=r['a'],r['end'],r['width']
    ids=[j for j,p in enumerate(parts) if (p[0],p[1],p[4])==(a,z,m)]
    j,=ids
    k=h[:8],i,j
    assert k not in W
    layer[k]=parts[j][-1]
    W[k]=r
for ex in c.ATLAS_DELTAS:
    for h,i,j,d in c.checked(ex,'delta'):
        k=h,i,j
        if k in W:layer[k]=incremental(layer[k],d,W[k]['width'])
labels=Counter()
earlier=Counter()
row_count=0
cases=[]
delta=[]
plain_prior=0
for k,r in sorted(W.items()):
    prior=layer[k]
    plain_prior+=sum(b-a for a,b,l,*_ in prior if l=='plain')
    out=[]
    applied=0
    for a,z,name,node,witness in r['fields']:
        assert 0<=a<z<=r['width'] and name.startswith('nativeTopology.')
        if name=='nativeTopology.SHELL.body' and witness=='shellWithNullDirectOwner':
            name='nativeTopology.SHELL.nullDirectBody'
        row_count+=1
        j=bisect_right(prior,a,key=lambda x:x[0])-1
        covered=0
        for p,q,l,*_ in prior[j:]:
            if p>=z:break
            x,y=max(p,a),min(q,z)
            if x>=y:continue
            covered+=y-x
            if l=='plain':
                out.append([x,y,name,1683,'plain'])
                labels[name]+=y-x
                applied+=y-x
            else:
                earlier[l]+=y-x
        assert covered==z-a
    if out:delta.append([*k,out])
    cases.append([r['h'],r['i'],r['c'],r['a'],r['end'],r['rf'],r['expanded'],r['width'],applied,r['framesByWitness'],r['spanDigest'],r['refusals']])
assert len(W)==553 and len(N['rows'])==1566
assert row_count==O['counts']['typed spans']
new=sum(labels.values())
assert new+sum(earlier.values())==O['counts']['typed bytes']
b=(json.dumps(delta,separators=(',',':'))+'\n').encode()
destination.write_bytes(b)
proof=dict(deltaSHA256=sha256(b).hexdigest(),original=O['counts'],net=N['counts'],
           bytesByNewLabel=labels,bytesByPreservedLabel=earlier,priorPlainBytes=plain_prior,
           remainingPlainBytes=plain_prior-new,refinedExpandedBytes=new,framesWithRefinements=len(delta),
           originalFrames=cases,netFrameDigest=sha256(json.dumps(N['rows'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),
           originalSummaryDigest=sha256(raw_orig.read_bytes()).hexdigest(),
           netSummaryDigest=sha256(raw_net.read_bytes()).hexdigest(),netByLabel=N['families'],originalByLabel=O['families'],
           controls={g:J['controls'] for g,J in [('original',O),('net',N)]},
           outcomes={g:J['outcomes'] for g,J in [('original',O),('net',N)]},
           versions={g:J['byVersion'] for g,J in [('original',O),('net',N)]})
print(json.dumps(proof,sort_keys=True,separators=(',',':')))
