from hashlib import sha256
from pathlib import Path
import json
import sys

s,rank=map(Path,sys.argv[1:3])
d=Path(sys.argv[3]) if len(sys.argv)==4 else s/'EXP2262'
def read(p):
    return json.loads(p.read_bytes())
def e(n,p):
    return read(s/f'EXP{n}'/p)

prior=e(2256,'ledger.json')
b=rank.read_bytes()
assert sha256(b).hexdigest()==prior['rankSHA256']
key=('copiedNamingLink.savedSecond','feature.name')
R={(h,i,a,b):(code,n) for h,i,code,a,b,l,r,n,role in json.loads(b)['rows']
   if role=='Config-N-ResolvedFeatures' and (l,r)==key}
assert len(R)==200 and sum(t[3]-t[2] for t in R)==39303
A,B=[read(d/(k+'.json')) for k in ('original','net')]
assert A['counts']==dict(exactStamp=1,gaps=200,keywordPlane=1,literalPair=1,sameRFPlane=1,shiftedComponent=0,typedComponent=1)
assert B['counts']==dict(componentGuardRefused=3,exactStamp=0,keywordPlane=1,literalPair=4,sameRFPlane=1,shiftedComponent=0,typedComponent=1)
h,i,c,a,z,p,q,keyid,named,scoped,exact,shift,wrong,digest,clock=A['rows'][0]
assert len(A['rows'])==len(B['rows'])==1 and h!=B['rows'][0][0]
assert B['rows'][0][7]==2 and B['rows'][0][8] and B['rows'][0][9] and not B['rows'][0][10]
code,n=R[h,i,a,z]
assert code==c==18000 and z<=n and a<p<q<q+8<z and q==217986 and keyid==2
assert named and exact and not shift and wrong==8 and scoped==[4079] and clock==[[4079,4232]]
assert len(digest)==64
known=[]
for h1,i1,j,W in e(2181,'delta-and-ledger.json')['delta']:
    assert j is None
    if h1[:8]==h[:8] and i1==i:known.extend((x,y) for x,y,*_ in W)
for exp in (2186,2194,2198,2215,2236,2243,2250,2253):
    for h1,i1,x,y,*_ in e(exp,'proposal.json'):
        if h1[:8]==h[:8] and i1==i:known.append((x,y))
P=read(d/'proposal.json')
assert P==[[h,i,q+off,q+off+4,'parallelPlaneReference.'+field,'outside',a,z,*key,digest]
           for off,field in ((0,'planeFeatureIdLE32'),(4,'planeSavedSecondLE32'))]
assert all(q+8<=x or y<=q for x,y in known)
L=prior['offsetNamespaces'];L['extracted']-=8;L['resolvedFeatures']-=8
assert L==dict(extracted=6621267,ordinaryConfig=783047,resolvedFeatures=3691146,staticExpanded=671,
               optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2264,added=[[2262,'Config-N-ResolvedFeatures',8]],offsetNamespaces=L,
                      rankSHA256=prior['rankSHA256']),sort_keys=True,separators=(',',':')))
