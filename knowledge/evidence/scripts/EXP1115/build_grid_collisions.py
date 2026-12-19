"""Check for cylinder mode and floor collisions in verified build groups."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

pairs,source,grids=map(Path,sys.argv[1:])
V={(r['file'],r['config']):r for r in json.loads(lzma.decompress(pairs.read_bytes()))['rows']
   if r['anyHistory']or r['independentFiles']}
parts=json.loads(source.read_text())
S={r['file']:r for r in parts}
grid=json.loads(lzma.decompress(grids.read_bytes()))['rows']
modes=[(r['file'],r['code'],None,'A' if r['mode'] else 'B')for r in parts if r['consistent']]
floors=[(r['file'],r['code'],b['body'],b['floor'])for r in grid for b in r['bodies']
        if b['lo']>=b['hi'] and b['floor'] in (12,24)]
cases={'mode':modes,'measuredFloor':floors}
out={}
for name,rows in cases.items():
    C=Counter()
    G=[defaultdict(list),defaultdict(list)]
    for d,code,body,observed in rows:
        s=S.get(d)
        if not s or s['config'] is None or not s['schema']:
            C['noNativeSourceConfig']+=1
            continue
        if s['code']!=code:
            C['differentSaveCode']+=1
            continue
        k=d,int(s['config'])
        if k not in V:
            C['noCheckedBuildPair']+=1
            continue
        C['admitted']+=1
        case=dict(file=d,body=body,observed=observed,config=k[1])
        p=(code,*V[k]['stored'])
        G[0][p].append(case)
        G[1][(*p,s['schema'])].append(case)
    record=dict(counts=C,total=len(rows))
    for label,g in zip(('saveAndBuild','alsoNativeSchema'),G):
        mixed=[(k,a)for k,a in sorted(g.items())if len({v['observed']for v in a})>1]
        record[label]=dict(groups=len(g),mixedGroups=len(mixed),
                           casesInMixedGroups=sum(len(a)for k,a in mixed),mixed=mixed)
    out[name]=record
print(json.dumps(out,indent=1))
