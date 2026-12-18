from collections import Counter
import json
from pathlib import Path
import struct,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}')for x in (183,195,203)]
from arrays import inputs
from parameters import keyword
from feature_nodes import candidates,features_tag

root,maps=map(Path,sys.argv[1:])
R=[]
L=Counter()
for f in inputs(root,maps):
    if f['version']!=9000:
        continue
    ss={v['type']:v for v in f['streams']}
    K=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
    if not K:
        L['missingKeywordStream']+=1
        continue
    S={key for key,kind in keyword(K)[0].items()if kind=='Extrusion'}
    if not S:
        L['noTypedExtrusion']+=1
        continue
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']
        W=[]
        for a,z,i,n in candidates(b,features_tag(b)):
            if (i,n) not in S:
                continue
            flag=struct.unpack_from('<I',b,z+18)[0]
            W.append(dict(id=i,start=a,end=z,name=n,flag=flag,
                          shiftedMinus1=struct.unpack_from('<I',b,z+17)[0],
                          shiftedPlus1=struct.unpack_from('<I',b,z+19)[0]))
        if W:
            R.append(dict(file=f['sha'],code=f['version'],stream=s['id'],rows=W))
print(json.dumps(R,indent=1))
