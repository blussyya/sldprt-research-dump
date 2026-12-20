import collections as C, json,sys
from pathlib import Path
S, HEADER, STAMPS = map(Path, sys.argv[1:4])
sys.path.insert(0,str(S/'EXP1465'))
from coverage import read,merge,checked,ATLAS_DELTAS
A=read(186,'atlas')
D={(h,i):r for h,i,r in read(186,'ledger') if h in {x[:8] for x in A}}
layers=[]
for k in ATLAS_DELTAS:
    layers.append({(h,i):r for h,i,j,r in checked(k,'delta') if j is None})
fields=C.Counter(); gaps=C.Counter(); proof=[]
extra={}
for h,g,c,sel,act,stamp,agree,_,_,models,exact,log,close,shifted,path,diffs,tail in json.load(HEADER.open())['rows']:
    if h not in A or g!='original' or c!=15000 or not agree or exact or len(tail)!=1:continue
    config,shift,w0,w1,same=tail[0]
    assert shift==2 and same and config==sel and len(diffs)==1
    i,p,_,_,off0,off1,*_=diffs[0]
    assert i==config
    s0=p-off0+shift;s1=p-off1+shift
    extra[h,-1]=(s0,s0+w0);extra[h,config]=(s1,s1+w1)
for h,_,_,i,e,loc in json.load(STAMPS.open())['rows']:
    if h not in A:continue
    family='Header2' if i==-1 else 'Config-N-ModelHeader'
    streams=[(k,n) for k,(f,n,_) in enumerate(A[h][4]) if f==family]
    if len(streams)!=1:continue
    index,n=streams[0]
    prior=D[h[:8],index]
    for layer in layers:
        patch=layer.get((h[:8],index))
        if patch:prior=merge(prior,patch,n)
    if (h,i) in extra:
        a,z=extra[h,i]
        overlaps=[[max(x,a),min(y,z),label] for x,y,label,*_ in prior if x<z and y>a]
        assert overlaps==[[a,z,'outside']]
        proof.append([h,index,a,z,'secondCString',overlaps])
    pair=[(e+x,e+x+12) for x in loc[2] if x+12 in loc[0]]
    if len(pair)!=1:continue
    for q,p in zip(pair[0],(8,0)):
        overlaps=[[max(a,q),min(z,q+4),label] for a,z,label,*_ in prior if a<q+4 and z>q]
        fields[family,p,tuple(x[2] for x in overlaps)]+=1
        proof.append([h,index,q,q+4,p,overlaps])
    for j,(a,z,l,*_) in enumerate(prior):
        if l=='outside':
            before=prior[j-1][2] if j else None
            after=prior[j+1][2] if j+1<len(prior) else None
            gaps[family,before,after]+=z-a
print(json.dumps({'counts':sorted([*k,v] for k,v in fields.items()),'gaps':[[*k,v] for k,v in gaps.most_common(20)],'rows':sorted(proof)},separators=(',',':')))

