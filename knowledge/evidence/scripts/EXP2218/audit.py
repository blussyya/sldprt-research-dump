from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys

s,rank=map(Path,sys.argv[1:])
def read(e,n):return json.loads((s/f'EXP{e}'/n).read_bytes())
old=read(2200,'ledger.json')
raw=rank.read_bytes()
assert sha256(raw).hexdigest()==old['rankSHA256']
role='Config-N-ResolvedFeatures'
neighbors=('topologyReference.namingSavedSecond','directNameCopyFrame.classTag')
C=[r for r in json.loads(raw)['rows'] if r[-1]==role and tuple(r[5:7])==neighbors and r[4]-r[3]==20]
assert len(C)==261
G={(h,i,a,z):(c,n) for h,i,c,a,z,_,_,n,_ in C}
assert len(G)==261 and C==read(2215,'scope.json')['rows']
prior=defaultdict(list)
for h,i,j,slots in read(2181,'delta-and-ledger.json')['delta']:
    assert j is None
    prior[h[:8],i].extend((a,b) for a,b,*_ in slots)
for n in (2186,2194,2198):
    for h,i,a,b,*_ in read(n,'proposal.json'):
        prior[h[:8],i].append((a,b))
for h,i,c,a,z,_,_,n,_ in C:
    assert 0<=a<z<=n and all(z<=x or y<=a for x,y in prior[h[:8],i])

A={(w['h'],w['i'],w['a'],w['z']):w for w in read(2215,'native-original.json')}
assert A.keys()==G.keys()
proposal=read(2215,'proposal.json')
assert len(proposal)==260
total=0;seen=set();types=Counter()
for h,i,a,b,field,label,t,z,l,r,k in proposal:
    key=h,i,t,z
    c,n=G[key];w=A[key]
    assert field=='topologyReference.ownedNativeLeafWordLE32' and label=='outside' and tuple((l,r))==neighbors
    assert 0<=a==t<b==a+4<z<=n and z-a==20 and w['c']==c
    assert w['exact'] and not w['shifted'] and not w['wrongSide'] and w['types']==[k] and k in (72,74)
    assert key not in seen and all(b<=x or y<=a for x,y in prior[h[:8],i])
    prior[h[:8],i].append((a,b));seen.add(key);total+=b-a;types[k]+=1
assert total==1040 and types=={72:63,74:197}
missing,=A.keys()-seen
assert not A[missing]['exact']
assert sum(A[k]['nativeFaceCount']>1 for k in seen)==189
net=read(2215,'native-net.json')
strict=sum(bool(w['exact'] and not w['shifted'] and not w['wrongSide'] and len(w['types'])==1) for w in net)
assert len(net)==222 and sum(bool(w['exact']) for w in net)==213 and strict==211
assert sum(bool(w['wrongSide']) for w in net)==2 and not any(w['shifted'] for w in net)
x=old['offsetNamespaces'];x['extracted']-=total;x['resolvedFeatures']-=total
assert x==dict(extracted=6622885,ordinaryConfig=783047,resolvedFeatures=3692764,
                 staticExpanded=671,optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2218,added=[[2215,role,total]],offsetNamespaces=x,proposalCount=len(seen),
                      originalNativeTypeCounts=types,netStrictCount=strict,netCandidateCount=len(net),
                      rankSHA256=old['rankSHA256']),sort_keys=True,separators=(',',':')))
