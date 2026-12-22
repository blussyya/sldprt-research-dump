from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

s,rank=map(Path,sys.argv[1:3])
ec=Path(sys.argv[3]) if len(sys.argv)==4 else s/'EXP2243'
def read(path):
    return json.loads(path.read_bytes())
def e(n,p):
    return read(s/f'EXP{n}'/p)

prior=e(2237,'ledger.json')
b=rank.read_bytes()
assert sha256(b).hexdigest()==prior['rankSHA256']
key=('copiedNamingLink.savedSecond','copiedNamingLink.shortTag')
indexed={(h,i,a,b):(code,n) for h,i,code,a,b,l,r,n,role in json.loads(b)['rows']
         if role=='Config-N-ResolvedFeatures' and (l,r)==key and b-a==32}
assert len(indexed)==176 and len({j[0] for j in indexed})==6
unknown=defaultdict(list)
for h,i,j,W in e(2181,'delta-and-ledger.json')['delta']:
    assert j is None
    unknown[h[:8],i].extend((a,b) for a,b,*x in W)
for exp in (2186,2194,2198,2215,2236):
    for h,i,a,b,*_ in e(exp,'proposal.json'):
        unknown[h[:8],i].append((a,b))
O=read(ec/'original.json')
N=read(ec/'net.json')
assert len(O)==144 and len(N)==18
assert len({x['h'] for x in N})==11 and len({x['c'] for x in N})==7
assert not any(any(x['own']['middleShift']+x['own']['middleMix']) for x in O+N)
assert sum(bool(x['own']['middlePrimary']) for x in N)==16
assert sum(x['own']['middleRollback'] for x in N)==156
assert set().union(*(set(x['own']['middleTypes']) for x in N))=={'57','59'}
proof={(x['h'],x['i'],x['a'],x['z']):x for x in O}
assert len(proof)==144 and not (set(x['h'] for x in O)&set(x['h'] for x in N))
written=Counter()
for h,i,p,q,label,old,a,b,l,r,digest in read(ec/'proposal.json'):
    x=proof[h,i,a,b]; claims=x['own']; c,size=indexed[h,i,a,b]
    assert (l,r)==key and old=='outside' and c==x['c']==18000 and x['guard']
    assert q-p==4 and 0<=a<p<q<b<=size and digest==x['digest'] and len(digest)==64
    assert claims['middlePrimary']==1 and claims['middleRollback']==13 and claims['middleDistinctSameBody']==14
    assert claims['middleFaceCount']==[36,36] and set(claims['middleTypes'])=={'124'}
    assert claims['leftTwo']==0 and claims['middleMixEligible']==19
    field={20:'featureIdLE32',24:'savedSecondLE32'}[p-a]
    assert label==f'copiedNamingLink.middleNativeStamp.{field}'
    known=unknown[h[:8],i]
    assert all(q<=x or y<=p for x,y in known)
    known.append((p,q))
    written[field]+=q-p
assert written==dict(featureIdLE32=576,savedSecondLE32=576)
assert len({h for h,*_ in proof})==1
added=sum(written.values())
L=prior['offsetNamespaces'];L['extracted']-=added;L['resolvedFeatures']-=added
assert L==dict(extracted=6621689,ordinaryConfig=783047,resolvedFeatures=3691568,staticExpanded=671,
               optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2249,added=[[2243,'Config-N-ResolvedFeatures',added]],offsetNamespaces=L,
                      rankSHA256=prior['rankSHA256']),sort_keys=True,separators=(',',':')))
