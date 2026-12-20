"""Map exact reviewed native attribute spans without replacing earlier labels."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

S,original,net,destination=map(Path,sys.argv[1:])
S=S.absolute()
base=S/'EXP1683'/'coverage.py'
spec=spec_from_file_location('selected_coverage',base)
c=module_from_spec(spec)
spec.loader.exec_module(c)
assert Path(c.__file__).absolute()==base and c.ATLAS_DELTAS[-1]==1683
sys.path.insert(0,str(S/'EXP1641'))
from check_audit_merge import incremental

A=c.read(186,'atlas')
O=json.load(open(original))
N=json.load(open(net))
T=json.load(lzma.open(S/'EXP1683'/'proof.json.xz'))
old={tuple(r[:5]):tuple(r[5:8]) for r in T['originalFrames']}
assert len(old)==len(O['rows'])==553 and len(N['rows'])==1566
W={};layers={}
for q in O['rows']:
    h,i,a,z,n,cv=[q[k]for k in ('h','i','a','end','width','c')]
    assert old.pop((h,i,cv,a,z))==(q['rf'],q['expanded'],n)
    code,_,_,_,streams=A[h]
    kind,_,pt=streams[i]
    assert kind=='Config-N-ResolvedFeatures' and code==cv
    j,=[j for j,p in enumerate(pt) if (p[0],p[1],p[4])==(a,z,n)]
    key=h[:8],i,j
    assert key not in W
    W[key]=q
    layers[key]=pt[j][-1]
assert not old
for ex in c.ATLAS_DELTAS:
    for h,i,j,p in c.checked(ex,'delta'):
        key=h,i,j
        if key in W:layers[key]=incremental(layers[key],p,W[key]['width'])
applied=[]; summary=Counter(); old_labels=Counter(); blocked=Counter(); details=[]
for k,q in sorted(W.items()):
    layer=layers[k]
    out=[]
    for a,z,role,node in q['fields']:
        assert 0<=a<z<=q['width']
        j=bisect_right(layer,a,key=lambda r:r[0])-1
        covered=[]
        for u,v,l,*_ in layer[j:]:
            if u>=z:break
            x,y=max(u,a),min(v,z)
            if x<y:covered.append((x,y,l))
        assert sum(v-u for u,v,l in covered)==z-a
        if all(l=='plain' for _,_,l in covered):
            out.append([a,z,role,1684,'plain']);summary[role]+=z-a
        else:
            for u,v,l in covered:old_labels[l]+=v-u
            blocked[role]+=1
    if out:applied.append([*k,out])
    details.append([q['h'],q['i'],q['c'],q['a'],q['end'],q['rf'],q['expanded'],q['width'],
                    q['fieldsCount'],q['digest'],q['labels'],len(out)])
assert sum(summary.values())+sum(old_labels.values())==O['counts']['verifiedBytes']
b=(json.dumps(applied,separators=(',',':'))+'\n').encode()
destination.write_bytes(b)
proof=dict(original=O['counts'],net=N['counts'],shapes={x:y['shapes'] for x,y in [('original',O),('net',N)]},
           controls={x:y['controls'] for x,y in [('original',O),('net',N)]},
           scalarCases=[[r['h'],r['i'],r['a'],r['scalarCases']] for r in O['rows'] if r['scalarCases']],
           deltaSHA256=sha256(b).hexdigest(),newByLabel=summary,priorLabels=old_labels,withheldFields=blocked,
           originalFrames=details,netFrameDigest=sha256(json.dumps(N['rows'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),
           framesRefined=len(applied),newBytes=sum(summary.values()))
print(json.dumps(proof,sort_keys=True,separators=(',',':')))
