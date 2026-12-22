from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,E,V,R=map(Path,sys.argv[1:])
read=lambda p:json.loads(p.read_bytes())
P=S/'EXP2417/ledger.json'
A=read(P);base=A['offsetNamespaces']
digest=sha256(R.read_bytes()).hexdigest()
assert A['through']==2417 and A['rankSHA256']==digest
rank={(h,i,a,z):(c,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
    if (l,r,k)==('checkedCopiedName.nativeWord7','feature.name','Config-N-ResolvedFeatures')}
raw=read(E/'proposal.json');e=defaultdict(list)
used=defaultdict(list)
for h,i,j,old in A['extractedDelta']:
    assert j is None
    used[h,i].extend((a,z)for a,z,*_ in old)
for h,i,a,z,name,status,l,r,sha in raw:
    c,n=rank[h,i,l,r]
    assert z==a+40 and l<a<z<r<=n and len(sha)==64
    assert name=='topologyReferencePrefix.exactSavedBitsRepeat' and status=='outside'
    assert not any(a<q and p<z for p,q in used[h,i])
    used[h,i].append((a,z))
    e[h,i].append([a,z,name,2428,'plain'])
assert len(raw)==5
er=[[h,i,None,sorted(r)] for (h,i),r in sorted(e.items())]

a=read(V/'original.json')
N=json.loads(lzma.decompress((V/'net.json.xz').read_bytes()))
assert N['counts']['prefix']==557 and N['counts']['displacedPrefix']==0
prefix,=a['original'];pair=a['createdPair']
k=prefix['h'],prefix['i'],prefix['j']
assert k==(pair['h'],pair['i'],pair['j']) and prefix['expanded']==pair['expanded'] and prefix['c']==7000
assert pair['header']['featureExactCreated']==1 and pair['header']['hits'][0][2]
orig=next(x for x in read(S/'EXP1682/proof.json')['streams'] if (x['h'],x['i'],x['j'])==k)
assert prefix['expanded']==orig['expandedHash']
spent=[]
for n in (1682,2110):
    p=S/f'EXP{n}'/('delta.json.xz' if n==1682 else 'delta.json')
    b=p.read_bytes()
    for h,i,j,r in json.loads(lzma.decompress(b) if p.suffix=='.xz' else b):
        if (h[:8],i,j)==(k[0][:8],*k[1:]):
            spent.extend((a,z)for a,z,*_ in r)
visual=[[pair['a'],pair['z'],pair['field'],2430,'plain'],
        *[[p0,p1,'expandedVisual.topologyReference.'+n,2430,'plain'] for p0,p1,n in prefix['framingFields']]]
assert sum(y-x for x,y,*_ in visual)==48 and a['mapped']==48 and a['remainder']==623
for p0,p1,*_ in visual:
    assert sum(lo<=p0<p1<=hi for lo,hi,*_ in orig['gaps'])==1
    assert not any(p0<hi and lo<p1 for lo,hi in spent)
    spent.append((p0,p1))
left={**base,'extracted':base['extracted']-200,'resolvedFeatures':base['resolvedFeatures']-200,
      'staticExpanded':base['staticExpanded']-48}
assert (left['extracted'],left['resolvedFeatures'],left['staticExpanded'])==(6614666,3687058,623)
print(json.dumps(dict(through=2431,offsetNamespaces=left,extractedDelta=er,
                      staticExpandedDelta=[[*k,sorted(visual)]],rankSHA256=digest,
                      priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
