from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

N={r[0]:r for r in json.loads((P/'EXP169'/'counts.json').read_text())['noFaces']}
B={(d,i,offset):r for r in json.loads((P/'EXP174'/'bodies.json').read_text()) for d,i,_,_,offset in [r[:5]]}
L={(d,i,j):r for r in json.loads((P/'EXP174'/'names.json').read_text()) for d,i,j in [r[:3]]}
W=defaultdict(list)
for r in json.loads(Path(sys.argv[3]).read_text())['rows']:
    if r[0] in N:
        W[r[0],r[1]].append(r)
C=Counter()
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d not in N:
        continue
    C['noDisplayFaces']+=1
    b=[r for k,r in B.items() if k[0]==d]
    C['namedLocalBodies']+=len(b)
    C['namedBodiesWithMatchingFeature']+=sum(tuple(r[:3]) in L for r in b)
    if not any(k[0]==d for k in W):
        continue
    C['partsWithLocalGuidJoins']+=1
    m=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    idx={(int(n.get('id')),n.get('Name')) for n in xml(m) if n.get('id') and n.get('Name')}
    selected=set()
    for stream in f['streams']:
        i=stream['id']
        if (d,i) not in W:
            continue
        buf=stream['data']
        nodes=sorted((p,k) for p,z,k,n in candidates(buf,features_tag(buf)) if not m or (k,n) in idx)
        for _,_,code,a,z,source,owner in W.pop((d,i)):
            body=B[d,source,owner[0]]
            name=L[tuple(body[:3])]
            assert name[3]==i and body[5] in (0,1)
            ftr=max((p,k) for p,k in nodes if p<a)
            C['exactGuidJoins']+=1
            C['sameSourceFeature']+=ftr[1]==name[6]
            C['withKeywordsIndex']+=bool(m)
            C['sameSourceFeatureWithKeywordsIndex']+=bool(m) and ftr[1]==name[6]
            C['bodyGuidJoins']+=owner[4]==12
            C['faceGuidJoins']+=owner[4]==14
            selected.add((d,source,owner[0]))
            out.append([d,i,code,a,z,source,owner[0],owner[4],owner[5],body[6],body[11],name[6],ftr[1]])
    C['localSectionsWithGuidJoins']+=len(selected)
    C['allLocalSectionsHaveGuidsInSelectedParts']+=len(selected)==len(b)
assert not W
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
