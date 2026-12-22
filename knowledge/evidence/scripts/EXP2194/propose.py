import json,sys
from pathlib import Path
S=Path(sys.argv[1])
old={}
for h,i,x,y,*_ in json.load(open(S/'EXP2186/proposal.json')):
    old.setdefault((h,i),[]).append((x,y))
G={(h,i,a,z):(l,r,n)for h,i,c,a,z,l,r,n,k in json.load(open(sys.argv[2]))['rows']}
P=[]
for h,i,c,k,p,q,z,cls,index,naming,other,shift,a,l,r in json.load(open(sys.argv[3]))['rows']:
    if not (index or naming) or shift:continue
    ll,rr,n=G[h,i,a,z]
    assert (l,r)==(ll,rr)==('crossArchiveNaming.storedSecond','crossArchiveNaming.featureClassTag')
    assert a<=p<q==z-2<=n and all(q<=x or y<=p for x,y in old.get((h,i),()))
    P.append([h,i,p,q,'crossArchiveNaming.literalNamingClassDeclaration','outside',a,z,l,r])
assert len(P)==13 and sum(q-p for h,i,p,q,*_ in P)==368
print(json.dumps(sorted(P),separators=(',',':')))
