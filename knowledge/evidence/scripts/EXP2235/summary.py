import json
from pathlib import Path
for group in ('original','net'):
    rows=json.loads(Path(__file__).with_name(group+'.json').read_text())
    print(group,len(rows))
    for side in ('own','sib'):
        scopes=[x[side] for x in rows]
        print(side, [(k,sum(s[k]>0 for s in scopes),sum(s[k] for s in scopes)) for k in ('states','witness','primary','rollback','faces')])
        for i in range(2):
            print(i,[sum(s['pairs'][i][j]>0 for s in scopes) for j in range(7)], [sum(s['pairs'][i][j] for s in scopes) for j in range(7)],
                  sum(s['distinctPairs'][i]>1 for s in scopes))
