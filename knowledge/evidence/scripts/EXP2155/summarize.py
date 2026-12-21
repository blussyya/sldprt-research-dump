from collections import Counter,defaultdict
from pathlib import Path
import json,sys

d=defaultdict(Counter); kinds=defaultdict(Counter); cases=[]
for r in json.loads(Path(sys.argv[1]).read_bytes()):
    c=d[r['group']]
    c['prior positive rows']+=1
    c[r['status']]+=1
    if r['status']!='selected source checked':
        continue
    n=len(r['accepted'])
    c['zero owner radius match']+=n==0
    c['multiple owner radius matches']+=n>1
    c['one owner radius match']+=n==1
    c['other atom with same feature and radius']+=bool(r['offAtomCount'])
    c['other owned face with same radius']+=bool(r['otherEqualRadiusCount'])
    c['shift matched an admitted typed owner']+=any(r['shifts'])
    if n!=1 or r['offAtomCount'] or any(r['shifts']):
        continue
    c['one exact scoped face without tested owner or shift rival']+=1
    c['other face has same radius without tested owner']+=bool(r['otherEqualRadiusCount'])
    body,atom,face,stored,surface,sameIDs=r['accepted'][0]
    kinds[r['group']][surface]+=1
    cases.append([r['group'],r['h'],r['i'],r['cfg'],r['code'],r['at'],body,atom,face,stored,surface,r['otherEqualRadiusCount']])
print(json.dumps(dict(counts=d,kinds=kinds,scopedMatches=sorted(cases)),sort_keys=True,separators=(',',':')))
