from pathlib import Path
import json,sys
S=Path(sys.argv[1])
d=S/'EXP2215'
ledger=json.load(open(S/'EXP2218/ledger.json'))
assert ledger['through']==2218
P={(h,i,a):(z,x,y,l,r)for h,i,a,z,k,old,x,y,l,r,t in json.load(open(d/'proposal.json'))}
Q={(h,i,a):(z,l,r,n)for h,i,c,a,z,l,r,n,k in json.load(open(d/'scope.json'))['rows']}
assert len(P)==260 and len(Q)==261
for (h,i,a),(z,x,y,l,r) in P.items():
    q,u,v,n=Q[h,i,a]
    assert a==x and z==a+4<y==q==a+20<=n and (l,r)==(u,v)
print(json.dumps(dict(through=2218,published=1040,remainingInAcceptedWindows=4160,remainingWindows=260,oneEntireRefusedWindow=20),sort_keys=True,separators=(',',':')))
