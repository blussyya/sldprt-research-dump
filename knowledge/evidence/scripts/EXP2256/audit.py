from hashlib import sha256
from pathlib import Path
import json
import sys

s,rank=map(Path,sys.argv[1:3])
d=Path(sys.argv[3]) if len(sys.argv)==4 else s/'EXP2253'
def read(path):
    return json.loads(path.read_bytes())
def e(n,p):
    return read(s/f'EXP{n}'/p)

prior=e(2252,'ledger.json')
R=rank.read_bytes()
assert sha256(R).hexdigest()==prior['rankSHA256']
P=read(d/'proposal.json')
(h,i,a,z,label,old,A,Z,l,r,digest),=P
assert label=='featureGap.exactPriorNamedTailCopy' and old=='outside' and (l,r)==('feature.tail','feature.name')
assert z-a==56 and A<a<z<Z and len(digest)==64
rows=[j for j in json.loads(R)['rows'] if j[-1]=='Config-N-ResolvedFeatures' and tuple(j[5:7])==(l,r)]
assert len(rows)==298 and sum(j[4]-j[3] for j in rows)==27140
H,=[j for j in rows if (j[0],j[1],j[3],j[4])==(h,i,A,Z)]
assert H[2]==17000 and Z<=H[7]
O,N=[read(d/(k+'.json')) for k in ('original','net')]
assert O['counts']['bothFlanks']==148 and O['counts']['withheldIndependentFlank']==150
assert N['counts']['bothFlanks']==2566 and not N['hits']
(h0,i0,c,A0,Z0,k,hits,d0),=O['hits']
assert (h,i,A,Z,digest)==(h0,i0,A0,Z0,d0) and c==H[2]
(role,p,q,starts,sources),=hits
assert (p,q)==(a,z) and role=='exactTyped56ByteTail' and len(starts)==len(sources)==1
assert sources[0]+56+12==A and k[role+'OwnLeft']==1 and k[role+'OwnRight']==k[role+'Shifted']==0
W=[]
for h1,i1,j,part in e(2181,'delta-and-ledger.json')['delta']:
    assert j is None
    if h1[:8]==h[:8] and i1==i:W.extend((x,y) for x,y,*_ in part)
for exp in (2186,2194,2198,2215,2236,2243,2250):
    for h1,i1,x,y,*_ in e(exp,'proposal.json'):
        if h1[:8]==h[:8] and i1==i:W.append((x,y))
assert all(z<=x or y<=a for x,y in W)
L=prior['offsetNamespaces'];L['extracted']-=56;L['resolvedFeatures']-=56
assert L==dict(extracted=6621275,ordinaryConfig=783047,resolvedFeatures=3691154,staticExpanded=671,
               optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2256,added=[[2253,'Config-N-ResolvedFeatures',56]],offsetNamespaces=L,
                      rankSHA256=prior['rankSHA256']),sort_keys=True,separators=(',',':')))
