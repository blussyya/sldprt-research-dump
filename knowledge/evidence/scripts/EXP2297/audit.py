from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import json,sys

S,D,R=map(Path,sys.argv[1:4])
load=lambda p:json.loads(p.read_bytes())
prior=load(S/'EXP2289/ledger.json')
H=sha256(R.read_bytes()).hexdigest()
assert prior['through']==2289 and H==prior['rankSHA256']
base=prior['offsetNamespaces']
assert base['extracted']==6621039 and base['ordinaryConfig']==783047
old=defaultdict(list)
for f,k in ((S/'EXP2181/delta-and-ledger.json','delta'),(S/'EXP2283/ledger.json','extractedDelta'),(S/'EXP2289/ledger.json','extractedDelta')):
    for h,i,j,r in load(f)[k]:
        assert j is None
        old[h,i].extend((a,b) for a,b,*_ in r)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in load(S/f'EXP{n}/proposal.json'):
        old[h,i].append((a,b))
rank={(h,i,a,z):(l,r,n) for h,i,c,a,z,l,r,n,k in load(R)['rows'] if k=='Config-N'}
rows=defaultdict(list)
for h,i,a,b,field,kind,lo,hi,l,r,streamDigest in load(D/'proposal.json'):
    assert len(h)==len(streamDigest)==64 and 0<=a==lo<b==a+1<=hi and kind=='outside'
    x,y,n=rank[h,i,lo,hi]
    assert hi<=n and (x,y)==(l,r)==('style.fontData','dimensionStyleTail.firstF64Unknown')
    assert field=='dimensionStylePrelude.definitionDraftingEnumLowByte'
    assert not any(a<z and p<b for p,z in old[h,i])
    assert not any(a<z and p<b for p,z,*_ in rows[h,i])
    rows[h,i].append([a,b,field,2294,'plain'])
delta=[[h,i,None,sorted(r)] for (h,i),r in sorted(rows.items())]
n=sum(b-a for h,i,j,r in delta for a,b,*_ in r)
assert n==200 and len({h for h,i,j,r in delta})==157
updated={**base,'extracted':base['extracted']-n,'ordinaryConfig':base['ordinaryConfig']-n}
print(json.dumps(dict(through=2297,offsetNamespaces=updated,extractedDelta=delta,
                      rankSHA256=H,priorLedgerSHA256=sha256((S/'EXP2289/ledger.json').read_bytes()).hexdigest()),sort_keys=True,separators=(',',':')))
