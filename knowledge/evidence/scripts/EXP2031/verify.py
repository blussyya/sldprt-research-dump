"""Join detached slots and history states to the two published scope checks."""
from collections import Counter
from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])
def load(n,f):
    return json.load(lzma.open(p/f'EXP{n}'/f,'rt'))
old=load(1967,'original-contrast.json.xz')
history=json.load(open(p/'EXP2030/proof.json'))['frames']
res={}
for line in lzma.open(p/'EXP1933/residual.ndjson.xz','rt'):
    h,i,j,spans=json.loads(line)
    res[h,i,j]={(a,b,k) for a,b,k,v in spans if k in ('BODY.next','BODY.previous') and v=='p'}
scopes={}; C=Counter(); R=Counter(); N=Counter(); stages={}; out=[]
for a,b,d in zip(json.load(sys.stdin),old,history,strict=True):
    for k in ('h','config','code','stream','frame','streamDigest','expandedDigest','bytes'):
        assert a[k]==b[k]==d[k]
    assert a['bodies']==b['bodies'] and a['worldLists']==b['worldLists']
    assert [a[x] for x in ('mode','history','ordinaryStream','ordinaryHead')]==[d[x] for x in ('mode','digest','ordinaryStream','ordinaryHead')]
    ref=[r[:2] for r in d['stages']]
    assert [r[:2] for r in a['comparisons']]==ref
    key=(a['h'],a['config'])
    specific=[r[:7] for r in a['comparisons']]
    assert scopes.setdefault(key,a['mode'])==a['mode']
    assert stages.setdefault(key,specific)==specific
    want=res.pop((a['h'],a['stream'],a['frame']))
    _,_,_,s0,s1=a['bodies'][0]
    slots=[]
    for k,s in [('next',s0),('previous',s1)]:
        x,y,t,cls,_,_,_=s
        if (x,y,'BODY.'+k) not in want:continue
        assert y-x==2 and cls=='unresolved' and t in (4,5,6)
        want.remove((x,y,'BODY.'+k))
        slots.append([k,x,y,t])
        C[k]+=1
        if not ref:C['withoutReplay']+=1
        for r in a['comparisons']:
            stage,fork,state,n,sig,list_len,types,atom_hits,strict_hits,neighbors,weak=r
            T=types[t-4]
            N[k,'absent' if T is None else str(T)]+=1
            R[k,'sourceAtomUnique']+=atom_hits==1
            R[k,'sourceAtomAmbiguous']+=atom_hits>1
            R[k,'strictSourceSignatureUnique']+=strict_hits==1
            R[k,'strictSourceSignatureAmbiguous']+=strict_hits>1
            R[k,'ordinarySameDirectionNonNull']+=bool(neighbors and neighbors[k=='previous'])
    assert not want
    C['frames']+=1;C['sourceAtomFrames']+=a['sourceAtom'];C['sourceSignatureFrames']+=a['sourceSignature']
    for k,x in zip(('bodyType','nodeId','highestNodeId','atom','modifier'),a['sourceComponents'],strict=True):
        C['presentSourceComponent.'+k]+=x
    out.append([a['h'],a['stream'],a['frame'],a['config'],a['code'],a['sourceAtom'],a['sourceSignature'],slots,
                [[r[0],*r[7:]] for r in a['comparisons'] if r[7] or r[8]]])
assert not res and C['frames']==289 and C['next']==284 and C['previous']==272
roll=Counter(r[2] for v in stages.values() for r in v)
print(json.dumps(dict(counts=dict(C),scopes=dict(Counter(scopes.values())),
  stateCounts=dict(roll),namespace=[[a,b,n] for (a,b),n in sorted(N.items())],
  signatureChecks=[[a,b,n] for (a,b),n in sorted(R.items())],
  stageRows=[[h,c,s] for (h,c),s in sorted(stages.items())],localRows=out),sort_keys=True,separators=(',',':')))
