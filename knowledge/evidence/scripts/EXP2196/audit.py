from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

s, rank = map(Path, sys.argv[1:])
r=rank.read_bytes()
prev=json.loads((s/'EXP2188/ledger.json').read_bytes())
assert sha256(r).hexdigest()==prev['rankSHA256']
index=defaultdict(list)
for h,i,c,a,z,l,k,n,role in json.loads(r)['rows']:
    if role=='Config-N':index[h,i].append((a,z,l,k,n))
prior=defaultdict(list)
for h,i,a,z,*_ in json.loads((s/'EXP2186/proposal.json').read_bytes()):prior[h,i].append((a,z))
spans=json.loads((s/'EXP2194/proposal.json').read_bytes())
for h,i,a,z,label,old,lo,hi,l,k in spans:
    assert label=='crossArchiveNaming.literalNamingClassDeclaration' and old=='outside'
    assert (l,k)==('crossArchiveNaming.storedSecond','crossArchiveNaming.featureClassTag')
    W,=[v for v in index[h,i] if v[:4]==(lo,hi,l,k)]
    assert lo<=a<z<hi<=W[4]
    assert all(z<=p or q<=a for p,q in prior[h,i]);prior[h,i].append((a,z))
n=sum(z-a for _,_,a,z,*_ in spans)
assert len(spans)==13 and n==368
new=prev['offsetNamespaces']
new['extracted']-=n
new['ordinaryConfig']-=n
assert new==dict(extracted=6623949,ordinaryConfig=783071,resolvedFeatures=3693804,
                 staticExpanded=671,optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2196,added=[[2194,'Config-N',n]],offsetNamespaces=new,
                      rankSHA256=prev['rankSHA256']),sort_keys=True,separators=(',',':')))
