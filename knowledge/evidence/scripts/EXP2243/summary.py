import json
from collections import Counter
from pathlib import Path
for group in ('original','net'):
    rows=json.loads(Path(__file__).with_name(group+'.json').read_text())
    print(group,len(rows),len(set(x['h'] for x in rows)),Counter(x['c'] for x in rows),sum(x['equalWords'] for x in rows))
    for side in ('own','siblings'):
        scopes=[r[side] for r in rows]
        for k,v in scopes[0].items():
            if isinstance(v,int):
                print(side,k,sum(s[k]>0 for s in scopes),sum(s[k] for s in scopes))
            if k=="middleFaceCount":
                x=[s[k] for s in scopes if s[k][0] is not None]
                print(side,k,[min(a for a,b in x),max(b for a,b in x)] if x else [])
                continue
            if isinstance(v,list):
                print(side,k,[sum(s[k][i] for s in scopes) for i in range(len(v))])
            if isinstance(v,dict):
                counts=Counter()
                for s in scopes:counts.update(s[k])
                print(side,k,counts)
