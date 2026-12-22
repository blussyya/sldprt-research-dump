from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys

S,rank=map(Path,sys.argv[1:])
def read(n,p):return json.loads((S/f'EXP{n}'/p).read_bytes())
prior=read(2218,'ledger.json')
b=rank.read_bytes()
assert sha256(b).hexdigest()==prior['rankSHA256']
idx=defaultdict(list)
for h,i,c,a,b,l,r,n,role in json.loads(b)['rows']:
    if role=='Config-N-ResolvedFeatures' and (l,r)==('parameterDisplayTail.emptyCString','feature.name'):
        idx[h,i].append((a,b,n))
assert sum(map(len,idx.values()))==284
known=defaultdict(list)
for h,i,j,W in read(2181,'delta-and-ledger.json')['delta']:
    assert j is None
    known[h[:8],i].extend((a,b) for a,b,*_ in W)
for n in (2186,2194,2198,2215):
    for h,i,a,b,*_ in read(n,'proposal.json'):
        known[h[:8],i].append((a,b))
writeup=read(2236,'original.json')
proof={(x['h'],x['i'],x['q'],x['end']):x for x in writeup['rows']}
N=read(2236,'net.json')
assert len(proof)==11 and N['counts']['admitted']==415 and N['acceptedFiles']==56
P=read(2236,'proposal.json'); total=0
for h,i,p,q,name,old,a,b,digest in P:
    y=proof.pop((h,i,p,q))
    g,=[v for v in idx[h,i] if v[:2]==(a,b)]
    assert g[1]<=g[2] and a<p<q<b and q-p==4 and p-a in (106,110)
    assert old=='outside' and name=='parameterDisplayTail.followingEmptyCountedCString'
    assert digest==y['streamSHA256'] and y['originalRightIndex'] and not (y['leftShiftHits'] or y['rightShiftHits'])
    assert all(q<=x or z<=p for x,z in known[h[:8],i])
    known[h[:8],i].append((p,q));total+=q-p
assert total==44 and not proof
L=prior['offsetNamespaces'];L['extracted']-=total;L['resolvedFeatures']-=total
assert L==dict(extracted=6622841,ordinaryConfig=783047,resolvedFeatures=3692720,staticExpanded=671,
               optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2237,added=[[2236,'Config-N-ResolvedFeatures',44]],offsetNamespaces=L,
                      rankSHA256=prior['rankSHA256']),sort_keys=True,separators=(',',':')))
