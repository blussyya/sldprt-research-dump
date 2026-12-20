"""Bind checked native boundary words to exact current header atlas ranges."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as atlas
natives=json.load(open(sys.argv[2]))
header={(r['h'],r['cfg']):r for r in json.load(open(sys.argv[3]))['rows']}
candidate={}
refusals=[]
files=atlas.read(186,'atlas')
for r in natives:
    s=r['byConfig'].get(str(r['owner']))
    if r['cfg']<0 or not s or not s['fullyAnalytic'] or not s['exactBits'] or any(v and v['exactBits'] for v in r['shifted']):
        continue
    h=r['h']
    cfg=r['cfg']
    family='Header2' if cfg<0 else 'Config-N-ModelHeader'
    v=header[h,cfg]
    size=v['after']+v['length']
    matching=[(i,n)for i,(k,n,_) in enumerate(files[h][4]) if k==family and n==size]
    if len(matching)!=1:
        refusals.append([h,cfg,'ambiguous directory extent',len(matching)])
        continue
    i,n=matching[0]
    candidate[h[:8],i]=h,cfg,r['offset'],n,family,s['exactBits'],s['surfaces'],s['curves']
ledger={(d,i):rs for d,i,rs in atlas.read(186,'ledger') if (d,i) in candidate}
for e in atlas.ATLAS_DELTAS:
    for d,i,j,p in atlas.checked(e,'delta'):
        if j is None and (d,i) in ledger:ledger[d,i]=atlas.merge(ledger[d,i],p,candidate[d,i][3])
out=[]
C=Counter()
for (d,i),(h,cfg,a,_,family,exact,surfaces,curves) in sorted(candidate.items()):
    q=ledger[d,i]
    if sum(max(0,min(a+80,z)-max(a,p)) for p,z,k,*_ in q if k=='outside')!=80:
        refusals.append([h,cfg,'not entirely outside',a]);continue
    typ='headerNativeBoundary'
    out.extend([h,i,a+p,a+z,typ+'.'+label]for p,z,label in (
        (0,24,'centerXYZMetresLE64'),(24,48,'maximumXYZMetresLE64'),(48,72,'minimumXYZMetresLE64'),(72,80,'halfDiagonalMetresLE64')))
    C[family]+=80
    C['exactBits' if exact else 'numericOnly']+=80
    if surfaces==['plane']:C['planar']+=80
    if curves==['line']:C['lineOnly']+=80
print(json.dumps(dict(counts=C,proposed=out,refusals=refusals),sort_keys=True,separators=(',',':')))
