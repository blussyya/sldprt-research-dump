"""Keep only exact paired workbook and native state witnesses."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as atlas
r=json.loads(Path(sys.argv[2]).read_text())
q=json.loads(Path(sys.argv[3]).read_text())
u={x['id'] for s in q for x in s['rows'] if not x['old'] and
   x['read']==x['workbook']==1 and x['headFaces']==0 and not x['prior']}
groups={}
for s in q:
    for x in s['rows']:
        if x['id'] in u and x['read']==x['workbook'] and bool(x['headFaces'])==(x['read']==0):
            groups.setdefault(x['stream'],[]).append(x)
assert len(u)==6 and all(len(v)==6 for v in groups.values())
h=r['h']
ss=atlas.read(186,'atlas')[h][4]
wanted={i:ss[i][1] for i in groups if ss[i][0]=='Config-N-ResolvedFeatures'}
assert len(wanted)==len(groups)
ledger={i:rs for d,i,rs in atlas.read(186,'ledger') if d==h[:8] and i in wanted}
for e in atlas.ATLAS_DELTAS:
    for d,i,j,rs in atlas.checked(e,'delta'):
        if d==h[:8] and i in wanted and j is None:
            ledger[i]=atlas.merge(ledger[i],rs,wanted[i])
counts=Counter()
out=[]
for i,ls in sorted(groups.items()):
    spans=[]
    for x in sorted(ls,key=lambda x:x['at']):
        a=x['at'];z=a+4
        prior=[k for p,q,k,*_ in ledger[i] if p<=a<z<=q]
        assert len(prior)==1 and prior[0] in ('outside','featureNode.fixedPrefixUnknown'),(i,x['id'],prior)
        counts[prior[0]]+=4
        spans.append([a,z,'featureNode.checkedSuppressionWordLE32'])
    out.append([h[:8],i,None,spans])
print(json.dumps(dict(prior=counts,rows=out),sort_keys=True,separators=(',',':')))
