from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

s,rank=map(Path,sys.argv[1:3])
ec=Path(sys.argv[3]) if len(sys.argv)==4 else s/'EXP2250'
def read(path):
    return json.loads(path.read_bytes())
def e(n,p):
    return read(s/f'EXP{n}'/p)

prior=e(2249,'ledger.json')
b=rank.read_bytes()
assert sha256(b).hexdigest()==prior['rankSHA256']
key=('shortFeatureBoxTransition.localTagsAndWordsUnknown','shortFeatureBox.saveCodeCopy')
indexed={(h,i,a,b):(code,n) for h,i,code,a,b,l,r,n,role in json.loads(b)['rows']
         if role=='Config-N-ResolvedFeatures' and (l,r)==key}
assert len(indexed)==183 and sum(k[3]-k[2] for k in indexed)==24356
known=defaultdict(list)
for h,i,j,W in e(2181,'delta-and-ledger.json')['delta']:
    assert j is None
    known[h[:8],i].extend((a,b) for a,b,*_ in W)
for exp in (2186,2194,2198,2215,2236,2243):
    for h,i,a,b,*_ in e(exp,'proposal.json'):
        known[h[:8],i].append((a,b))
O=read(ec/'original.json')
N=read(ec/'net.json')
assert len(O['rows'])==179 and len(N['rows'])==15
for z,w in ((O,179),(N,15)):
    assert z['counts']['bothLists']==z['counts']['latestHistoryExact']==z['counts']['savedReleaseExact']==w
    assert not any(z['counts'][k] for k in ('differentPriorMatches','shiftedSameRelease','shiftedCompleteSecond','changedCountComplete'))
assert O['counts']['differentPriorHistoryCodes']==898 and N['counts']['differentPriorHistoryCodes']==204
assert len({r[0] for r in O['rows']})==34 and len({r[0] for r in N['rows']})==4
assert {r[2] for r in O['rows']}=={15000,16000,17000,18000,19000}
assert {r[2] for r in N['rows']}=={14000,15000}
assert not ({r[0] for r in O['rows']}&{r[0] for r in N['rows']})
proof={(r[0],r[1],r[3],r[4]):r for r in O['rows']}
assert len(proof)==179
added=0
for h,i,p,q,label,old,a,b,l,r,digest in read(ec/'proposal.json'):
    row=proof.pop((h,i,a,b)); c,size=indexed[h,i,a,b]
    _,_,code,_,_,q0,n,m,digest0,match,shift,frame,count,latest=row
    assert (l,r)==key and (c,p,digest)==(code,q0,digest0) and len(digest)==64
    assert old=='outside' and label=='shortFeatureBoxTransition.interListSavedReleaseLE16'
    assert 0<=a<p<q<b<=size and q-p==2 and p==a-6+48+2*n and b==p+12+48+2*m
    assert match and latest and not (shift or frame or count)
    W=known[h[:8],i]
    assert all(q<=x or y<=p for x,y in W)
    W.append((p,q)); added+=q-p
assert not proof and added==358
L=prior['offsetNamespaces'];L['extracted']-=added;L['resolvedFeatures']-=added
assert L==dict(extracted=6621331,ordinaryConfig=783047,resolvedFeatures=3691210,staticExpanded=671,
               optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2252,added=[[2250,'Config-N-ResolvedFeatures',added]],offsetNamespaces=L,
                      rankSHA256=prior['rankSHA256']),sort_keys=True,separators=(',',':')))
