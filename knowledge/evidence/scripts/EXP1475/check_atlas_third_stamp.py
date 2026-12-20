import collections as C, json,sys
from pathlib import Path
S, PROOF = map(Path,sys.argv[1:3])
sys.path.insert(0,str(S/'EXP1469'))
from coverage import read,merge,checked,ATLAS_DELTAS
A=read(186,'atlas')
D={(h,i):r for h,i,r in read(186,'ledger') if h in {x[:8] for x in A}}
layers=[]
for k in ATLAS_DELTAS:
    layers.append({(h,i):r for h,i,j,r in checked(k,'delta') if j is None})
fields=C.Counter(); gaps=C.Counter(); proof=[]
for h,_,_,i,e,anchor,matches,alt,_ in json.load(PROOF.open())['rows']:
    if h not in A:continue
    family='Header2' if i==-1 else 'Config-N-ModelHeader'
    streams=[(k,n) for k,(f,n,_) in enumerate(A[h][4]) if f==family]
    if len(streams)!=1:continue
    index,n=streams[0]
    prior=D[h[:8],index]
    for layer in layers:
        patch=layer.get((h[:8],index))
        if patch:prior=merge(prior,patch,n)
    if len(matches)!=1 or alt:continue
    for q,p in [(matches[0][2],0)]:
        overlaps=[[max(a,q),min(z,q+4),label] for a,z,label,*_ in prior if a<q+4 and z>q]
        fields[family,p,tuple(x[2] for x in overlaps)]+=1
        proof.append([h,index,q,q+4,p,overlaps])
    for j,(a,z,l,*_) in enumerate(prior):
        if l=='outside':
            before=prior[j-1][2] if j else None
            after=prior[j+1][2] if j+1<len(prior) else None
            gaps[family,before,after]+=z-a
print(json.dumps({'counts':sorted([*k,v] for k,v in fields.items()),'rows':sorted(proof)},separators=(',',':')))

