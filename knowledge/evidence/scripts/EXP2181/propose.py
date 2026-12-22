from collections import defaultdict
from pathlib import Path
import json
import lzma
import sys

s, d = map(Path, sys.argv[1:])
read = lambda p: json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())
original = read(d/'original.json.xz')
net = read(d/'net.json.xz')
X = defaultdict(list)
for h,i,c,a,z,p,q,cl,status,proof in original['rows']:
    if status != 'accepted':continue
    parse,tagShifts,bodyShifts,independent = proof
    assert a<=p<q==z and not tagShifts and not bodyShifts and parse==independent
    X[h,i].append([p,q,'feature.namedBoundaryLiteral.declaration',2181,'outside'])
P = [[h,i,None,r] for (h,i),r in sorted(X.items())]
n = sum(z-a for _,_,_,rs in P for a,z,*_ in rs)
assert n==68 and sum(map(len,X.values()))==4
assert net['counts']['acceptedByClass']=={'Chamfer_c':340,'Fillet_c':172,'moRevolution_c':55}
prev = read(s/'EXP2169/ledger.json')['offsetNamespaces']
prev['extracted']-=n
prev['resolvedFeatures']-=n
print(json.dumps(dict(delta=P,bytes=n,offsetNamespaces=prev),sort_keys=True,separators=(',',':')))
