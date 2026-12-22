from pathlib import Path
from hashlib import sha256
import json,sys

S,P,R=map(Path,sys.argv[1:4])
load=lambda p:json.loads(p.read_bytes())
old=load(S/'EXP2283/ledger.json'); assert old['through']==2283
d=load(P/'proposal.json')
base=R.read_bytes()
assert old['rankSHA256']==sha256(base).hexdigest()
[[h,i,a,b,k,g,lo,hi,left,right,digest]]=d
assert a==276575 and b==a+4 and lo<a<b<hi and g=='outside'
assert h.startswith('1e794aad') and len(h)==64 and i==11 and len(digest)==64
r=[x for x in json.loads(base)['rows'] if x[:2]==[h,i] and x[3:7]==[lo,hi,left,right]]
assert len(r)==1 and r[0][-1]=='Config-N-ResolvedFeatures'
state=old['offsetNamespaces']
assert state['extracted']==6621043 and state['resolvedFeatures']==3690922
for h1,i1,j,args in old['extractedDelta']:
    if (h,i)==(h1,i1):
        assert j is None
        assert all(not (a<y and x<b) for x,y,*_ in args)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h1,i1,x,y,*_ in load(S/f'EXP{n}'/'proposal.json'):
        if (h,i)==(h1,i1):
            assert not (a<y and x<b)
for h1,i1,j,args in load(S/'EXP2181/delta-and-ledger.json')['delta']:
    if (h,i)==(h1,i1):
        assert j is None
        assert all(not (a<y and x<b) for x,y,*_ in args)
n={**state,'extracted':state['extracted']-4,'resolvedFeatures':state['resolvedFeatures']-4}
print(json.dumps({'through':2289,'offsetNamespaces':n,'extractedDelta':[[h,i,None,[[a,b,k,2286,'plain']]]],
                  'priorLedgerSHA256':sha256((S/'EXP2283/ledger.json').read_bytes()).hexdigest(),
                  'rankSHA256':old['rankSHA256']},sort_keys=True,separators=(',',':')))
