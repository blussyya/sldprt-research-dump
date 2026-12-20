from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

source,proof,syntax,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(source/'EXP1684'),str(source/'EXP1641')]
import coverage as c
from check_audit_merge import incremental

P=json.loads(proof.read_text())
assert P['group']=='Original'
A=c.read(186,'atlas')
layers={}
rows={}
for r in P['frames']:
    h,i=r['h'],r['i']
    code,_,_,_,stream=A[h]
    kind,_,parts=stream[i]
    assert kind=='Config-N-ResolvedFeatures' and code==r['c']
    j,=[j for j,p in enumerate(parts) if (p[0],p[1],p[4])==(r['a'],r['end'],r['width'])]
    k=h[:8],i,j
    assert k not in rows
    rows[k]=r
    layers[k]=parts[j][-1]
assert sha256(syntax.read_bytes()).hexdigest()=='63b52c7bd2def61353a9a96625a0a3ffec3b5d706a1ae543607d3f71e55219e4'
def apply(delta):
    for h,i,j,d in delta:
        k=h,i,j
        if k in rows:
            layers[k]=incremental(layers[k],d,rows[k]['width'])
for ex in c.ATLAS_DELTAS:
    apply(c.checked(ex,'delta'))
apply(json.loads(syntax.read_text()))
new=Counter()
preserved=Counter()
out=[]
count=0
for k,r in sorted(rows.items()):
    prior=layers[k]
    intervals=[]
    for a,z,label in r['candidateSpans']:
        assert 0<=a<z<=r['width']
        j=bisect_right(prior,a,key=lambda x:x[0])-1
        covered=0
        for p,q,old,*_ in prior[j:]:
            if p>=z:
                break
            x,y=max(a,p),min(z,q)
            if x>=y:
                continue
            covered+=y-x
            if old=='plain':
                intervals.append([x,y,label,1692,'plain'])
                new[label]+=y-x
            else:
                preserved[old]+=y-x
        assert covered==z-a
        count+=1
    if intervals:
        out.append([*k,intervals])
assert sum(new.values())+sum(preserved.values())==sum(P['bounds'].values())
output.write_text(json.dumps(out,separators=(',',':'))+'\n')
print(json.dumps({'candidateSpans':count,'candidateBytes':sum(P['bounds'].values()),
                  'mappedBytes':new,'retainedPriorBytes':preserved,
                  'mappedSpanCount':sum(len(x[3]) for x in out),'deltaSHA256':sha256(output.read_bytes()).hexdigest()},
                  sort_keys=True,separators=(',',':')))
