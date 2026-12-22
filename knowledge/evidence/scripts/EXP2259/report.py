from collections import Counter,defaultdict
import json,sys
scope=json.load(open(sys.argv[1]))
rows=json.load(open(sys.argv[2]))
counts={}
for side in ('own','sibling'):
    C=Counter()
    F=defaultdict(Counter)
    M=defaultdict(Counter)
    for r in rows:
        a=r[side]
        C['windowsWithNativeStates']+=a['states']>0
        for k in ('states','primary','rollback','jointEdgeVertex','onlyEdge','onlyVertex'):C[k]+=a[k]
        for k,v in a['fields'].items():F[k].update(v)
        for k,v in a['matches'].items():M[k].update({j:n for j,n in enumerate(v)})
    counts[side]=dict(counts=C,fields=F,matches=M)
print(json.dumps(dict(selection=scope['counts'],files=len({r['h'] for r in rows}),codes=sorted({r['c'] for r in rows}),counts=counts,rows=rows),sort_keys=True,separators=(',',':')))
